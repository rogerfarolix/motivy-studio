const { app, BrowserWindow, ipcMain, dialog, shell, clipboard, nativeTheme } = require('electron');
const { spawn } = require('child_process');
const http = require('http');
const path = require('path');
const fs = require('fs');
const os = require('os');

// ── Thème clair par défaut (basculable clair / sombre depuis l'UI) ─────────
nativeTheme.themeSource = 'light';

const API_HOST = '127.0.0.1';
const API_PORT = 8765;
const ROOT_DIR = path.resolve(__dirname, '..');
const PYTHON_DIR = path.join(ROOT_DIR, 'python');
const paquetDeb = process.env.MOTIVY_DEB === '1';
if (paquetDeb) app.setName('Motivy Studio');
// Lie la fenêtre à l'entrée de menu (icône du dock, bouton Épingler) : même nom que motivy-studio.desktop.
if (process.platform === 'linux') app.setDesktopName('motivy-studio.desktop');

let apiProcess = null;
let preparateur = null;
let mainWindow = null;

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.show();
      mainWindow.focus();
    }
  });
}

function checkHealth() {
  return new Promise((resolve) => {
    const req = http.get(`http://${API_HOST}:${API_PORT}/health`, { timeout: 1000 }, (res) => {
      res.setEncoding('utf8');
      let body = '';
      res.on('data', (chunk) => {
        body += chunk;
        if (body.length > 1024) {
          resolve('occupied');
          req.destroy();
        }
      });
      res.on('error', () => resolve('occupied'));
      res.on('end', () => {
        try {
          const etat = JSON.parse(body);
          const disponible = res.statusCode === 200 && etat.service === 'motivy-desktop-engine'
            && Boolean(etat.deb) === paquetDeb;
          resolve(disponible ? 'ready' : 'occupied');
        } catch {
          resolve('occupied');
        }
      });
    });
    req.on('error', (error) => resolve(error.code === 'ECONNREFUSED' ? 'unavailable' : 'occupied'));
    req.on('timeout', () => {
      resolve('occupied');
      req.destroy();
    });
  });
}

function preparerPython() {
  return new Promise((resolve, reject) => {
    preparateur = spawn('/usr/bin/python3', [path.join(PYTHON_DIR, 'preparer_linux.py')], {
      detached: true,
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let sortie = '';
    let erreur = '';
    preparateur.stdout.setEncoding('utf8').on('data', (chunk) => { sortie += chunk; });
    preparateur.stderr.setEncoding('utf8').on('data', (chunk) => { erreur += chunk; });
    preparateur.on('error', reject);
    preparateur.on('close', (code) => {
      preparateur = null;
      if (code === 0 && sortie.trim()) resolve(sortie.trim());
      else reject(new Error(erreur.trim() || 'La préparation du moteur a été interrompue.'));
    });
  });
}

async function ensurePythonBackend() {
  const etat = await checkHealth();
  if (etat === 'ready') return;
  if (etat === 'occupied') {
    throw new Error(`Le port ${API_PORT} est déjà utilisé. Ferme l’autre instance de Motivy ou le service qui l’utilise, puis réessaie.`);
  }

  const windows = process.platform === 'win32';
  const venv = path.join(PYTHON_DIR, 'venv', 'bin', 'python');
  const systemPython = windows ? 'py' : 'python3';
  const defaultPython = !windows && fs.existsSync(venv) ? venv : systemPython;
  const python = process.env.MOTIVY_PYTHON || (paquetDeb ? await preparerPython() : defaultPython);
  const args = ['-m', 'uvicorn', 'motivy_local.server:app', '--host', API_HOST, '--port', String(API_PORT), '--no-access-log'];
  apiProcess = spawn(python, args, {
    cwd: PYTHON_DIR,
    stdio: windows ? 'ignore' : ['ignore', 'inherit', 'inherit'],
    windowsHide: true,
  });
  let startupError;
  apiProcess.on('error', (error) => { startupError = error; });
  apiProcess.once('exit', (code, signal) => {
    startupError = new Error(`Python s’est arrêté (${signal || code}).`);
  });

  for (let i = 0; i < 40; i++) {
    if (await checkHealth() === 'ready') return;
    if (startupError) throw startupError;
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error('Le moteur local ne répond pas sur le port 8765.');
}

function createWindow(page = 'index.html') {
  mainWindow = new BrowserWindow({
    width: 1320,
    height: 860,
    minWidth: 1020,
    minHeight: 680,
    show: true,
    backgroundColor: '#f5f1ea',
    title: 'Motivy Studio',
    icon: path.join(__dirname, process.platform === 'win32' ? 'icon.ico' : 'icon.png'),
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
    mainWindow.focus();
  });

  mainWindow.loadFile(path.join(__dirname, 'renderer', page));
  // La fenêtre reste sur l'interface locale : aucune navigation ni nouvelle fenêtre vers une autre page.
  mainWindow.webContents.on('will-navigate', (ev) => ev.preventDefault());
  mainWindow.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
}

ipcMain.handle('motivy:api-token', async () => {
  try {
    const tokenFile = process.env.MOTIVY_TOKEN_FILE || path.join(os.homedir(), '.motivy', 'api_token');
    return fs.readFileSync(path.resolve(PYTHON_DIR, tokenFile), 'utf8').trim();
  } catch {
    return '';
  }
});

ipcMain.handle('motivy:pick-videos', async () => {
  const res = await dialog.showOpenDialog(mainWindow, {
    title: 'Choisir les vidéos filmées',
    properties: ['openFile', 'multiSelections'],
    filters: [
      { name: 'Vidéos', extensions: ['mp4', 'mov', 'mkv', 'webm', 'avi'] },
      { name: 'Tous les fichiers', extensions: ['*'] },
    ],
  });
  return res.canceled ? [] : res.filePaths;
});

ipcMain.handle('motivy:pick-images', async () => {
  const res = await dialog.showOpenDialog(mainWindow, {
    title: 'Choisir les photos',
    properties: ['openFile', 'multiSelections'],
    filters: [{ name: 'Images', extensions: ['jpg', 'jpeg', 'png', 'webp'] }],
  });
  return res.canceled ? [] : res.filePaths;
});

ipcMain.handle('motivy:pick-audio', async () => {
  const res = await dialog.showOpenDialog(mainWindow, {
    title: 'Choisir un fichier audio',
    properties: ['openFile'],
    filters: [{ name: 'Audio', extensions: ['mp3', 'wav', 'm4a', 'aac', 'ogg'] }],
  });
  return res.canceled ? null : (res.filePaths[0] || null);
});

// Ouvre un dossier ou un média produit par Motivy. Jamais un programme : un contenu piégé ne doit pas pouvoir
// lancer un exécutable via l'application.
const EXTENSIONS_OUVRABLES = new Set(['.mp4', '.mov', '.m4v', '.mkv', '.webm', '.avi', '.jpg', '.jpeg', '.png', '.webp',
  '.gif', '.mp3', '.wav', '.m4a', '.aac', '.ogg', '.json', '.md', '.txt', '.pdf', '.srt']);

function cheminOuvrable(targetPath) {
  if (typeof targetPath !== 'string' || !targetPath) return false;
  try {
    const st = fs.statSync(targetPath);
    return st.isDirectory() || (st.isFile() && EXTENSIONS_OUVRABLES.has(path.extname(targetPath).toLowerCase()));
  } catch {
    return false;
  }
}

ipcMain.handle('motivy:open-path', async (_ev, targetPath) => {
  if (!cheminOuvrable(targetPath)) return false;
  await shell.openPath(targetPath);
  return true;
});

ipcMain.handle('motivy:show-in-folder', async (_ev, targetPath) => {
  if (typeof targetPath !== 'string' || !fs.existsSync(targetPath)) return false;
  shell.showItemInFolder(targetPath);
  return true;
});

ipcMain.handle('motivy:open-external', async (_ev, url) => {
  // seulement des liens https vers GitHub ou le site de Motivy (notes de version, documentation)
  const ok = typeof url === 'string' && /^https:\/\/(github\.com|motivy\.nealix\.org)\//.test(url);
  if (ok) await shell.openExternal(url);
  return ok;
});

ipcMain.handle('motivy:copy-text', async (_ev, text) => {
  clipboard.writeText(String(text || ''));
  return true;
});

ipcMain.handle('motivy:set-theme', async (_ev, theme) => {
  const mode = theme === 'dark' ? 'dark' : 'light';
  nativeTheme.themeSource = mode;
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.setBackgroundColor(mode === 'dark' ? '#1a1816' : '#f5f1ea');
  }
  return mode;
});

app.whenReady().then(async () => {
  if (!gotLock) return;
  if (paquetDeb) createWindow('preparation.html');
  try {
    await ensurePythonBackend();
  } catch (error) {
    if (mainWindow?.isDestroyed()) return;
    dialog.showErrorBox('Motivy Studio', `Impossible de démarrer le moteur local.\n${error.message}`);
    app.quit();
    return;
  }
  if (mainWindow && !mainWindow.isDestroyed()) {
    await mainWindow.loadFile(path.join(__dirname, 'renderer', 'index.html'));
  } else if (!paquetDeb) createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('before-quit', () => {
  if (preparateur?.pid && preparateur.exitCode === null && preparateur.signalCode === null) {
    try { process.kill(-preparateur.pid, 'SIGTERM'); } catch (error) {
      if (error.code !== 'ESRCH') console.error(error);
    }
  }
  if (apiProcess && !apiProcess.killed) {
    apiProcess.kill();
  }
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

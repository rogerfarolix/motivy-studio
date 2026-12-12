const { spawn } = require('child_process');

const env = { ...process.env };
delete env.ELECTRON_RUN_AS_NODE;

const linux = process.platform === 'linux';
const args = linux ? ['--class=motivy-studio', `--ozone-platform-hint=${env.ELECTRON_OZONE_PLATFORM_HINT || 'auto'}`, '.'] : ['.'];
const electronExe = require('electron');
const child = spawn(electronExe, args, {
  cwd: __dirname,
  env,
  detached: !linux,
  stdio: linux ? 'inherit' : 'ignore',
});
child.on('error', (error) => {
  console.error(`Impossible de lancer Electron : ${error.message}`);
  process.exitCode = 1;
});
if (linux) {
  child.on('exit', (code) => { process.exitCode = code ?? 1; });
} else {
  child.unref();
}

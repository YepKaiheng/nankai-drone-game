const { app, BrowserWindow, Menu, shell, dialog } = require('electron');
const path = require('path');
const fs = require('fs');
const os = require('os');
const BOOT_LOG = path.join(os.tmpdir(), 'nankai_boot.log');
function boot(msg) { try { fs.appendFileSync(BOOT_LOG, new Date().toISOString() + ' ' + msg + '\n'); } catch (e) {} }
boot('main loaded');
process.on('uncaughtException', e => boot('uncaught: ' + (e && e.stack || e)));
process.on('unhandledRejection', e => boot('unhandled: ' + (e && e.stack || e)));

const APP_NAME = '南开空运';
const SAVE_DIR = path.join(app.getPath('appData'), 'NankaiDroneCpp');
app.setName(APP_NAME);
app.setPath('userData', SAVE_DIR);

let mainWindow = null;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1500,
    height: 940,
    minWidth: 1080,
    minHeight: 700,
    backgroundColor: '#1b1030',
    icon: path.join(__dirname, 'icon.ico'),
    title: '南开空运 · 八里台｜南开八里台迷你无人机调度',
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });

  mainWindow.loadFile(path.join(__dirname, 'app', 'index.html'));

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:/i.test(url)) shell.openExternal(url);
    return { action: 'deny' };
  });

  mainWindow.on('closed', () => { mainWindow = null; });
  return mainWindow;
}

function buildMenu() {
  const template = [
    {
      label: '游戏',
      submenu: [
        { label: '重新载入', accelerator: 'CmdOrCtrl+R', click: () => mainWindow && mainWindow.reload() },
        { type: 'separator' },
        { label: '退出', accelerator: 'Alt+F4', role: 'quit' }
      ]
    },
    {
      label: '存档',
      submenu: [
        {
          label: '打开存档文件夹',
          click: async () => {
            fs.mkdirSync(SAVE_DIR, { recursive: true });
            const err = await shell.openPath(SAVE_DIR);
            if (err) dialog.showErrorBox('无法打开存档文件夹', err);
          }
        },
        {
          label: '存档说明',
          click: () => dialog.showMessageBox(mainWindow, {
            type: 'info',
            title: '存档说明',
            message: '游戏会自动存档',
            detail: '积分、已购皮肤、荣誉与历史战绩保存在：\n' + SAVE_DIR + '\n\n卸载或移动 exe 不会删除存档；删除该文件夹会清空进度。'
          })
        }
      ]
    },
    {
      label: '帮助',
      submenu: [
        { label: '在线版', click: () => shell.openExternal('https://nankai-drone-game.vercel.app') },
        { label: 'GitHub 源码', click: () => shell.openExternal('https://github.com/YepKaiheng/nankai-drone-game') },
        { type: 'separator' },
        {
          label: '关于',
          click: () => dialog.showMessageBox(mainWindow, {
            type: 'info',
            title: '关于',
            message: '南开空运 · 八里台',
            detail: '南开八里台迷你无人机调度\n\n课程项目 · 桌面版 1.0.0'
          })
        }
      ]
    }
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

app.whenReady().then(() => {
  boot('app ready');
  buildMenu();
  boot('menu built');
  const win = createWindow();
  boot('window created id=' + win.id);
  win.webContents.on('did-fail-load', (e, code, desc, url) => boot('did-fail-load ' + code + ' ' + desc + ' ' + url));
  win.webContents.on('render-process-gone', (e, d) => boot('render-gone ' + JSON.stringify(d)));
  win.on('closed', () => boot('window closed'));

  const testArg = process.argv.find(a => a.startsWith('--selftest='));
  if (testArg) {
    const mode = testArg.split('=')[1];
    win.webContents.once('did-finish-load', async () => {
      try {
        fs.mkdirSync(SAVE_DIR, { recursive: true });
        const log = path.join(SAVE_DIR, 'selftest.log');
        if (mode === 'write') {
          await win.webContents.executeJavaScript("localStorage.setItem('__exe_selftest','ok')");
          fs.appendFileSync(log, 'WRITE_OK ' + new Date().toISOString() + '\n');
        } else {
          const v = await win.webContents.executeJavaScript("localStorage.getItem('__exe_selftest')");
          fs.appendFileSync(log, 'READ=' + v + ' ' + new Date().toISOString() + '\n');
        }
      } catch (e) {
        console.log('SELFTEST_ERROR=' + e.message);
      }
      setTimeout(() => app.quit(), 300);
    });
  }

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  boot('all windows closed');
  if (process.platform !== 'darwin') app.quit();
});
app.on('before-quit', () => boot('before-quit'));

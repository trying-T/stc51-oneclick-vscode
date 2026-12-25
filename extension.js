'use strict';
const vscode = require('vscode');
const { spawn } = require('node:child_process');
const { createHash } = require('node:crypto');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');

function activate(context) {
    const command = 'stc51.buildAndFlash';
    const output = vscode.window.createOutputChannel('STC51 烧录');
    const button = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 70);
    const driver = context.asAbsolutePath('backend/stc51.py');
    let busy = false;

    function isSource(uri) {
        return uri?.scheme === 'file' && /\.(asm|c|c51)$/i.test(uri.fsPath);
    }

    function refresh() {
        const uri = vscode.window.activeTextEditor?.document.uri;
        const visible = isSource(uri) && vscode.workspace.isTrusted &&
            vscode.workspace.getConfiguration('stc51', uri).get('enabled') === true;
        void vscode.commands.executeCommand('setContext', 'stc51.busy', busy);
        button.text = busy ? '$(sync~spin) STC51 烧录中' : '$(circuit-board) 编译并烧录';
        button.tooltip = busy ? '在“STC51 烧录”输出中查看进度' : '编译当前 51 源文件或所属工程并覆盖目标板的程序';
        button.command = busy ? undefined : command;
        if (visible || busy) button.show();
        else button.hide();
    }

    function run(args, silent = false) {
        return new Promise((resolve, reject) => {
            const proc = spawn('/usr/bin/python3', ['-I', '-B', '-u', driver, ...args], {
                cwd: context.extensionPath, stdio: ['ignore', 'pipe', 'pipe']
            });
            let stdout = '';
            let stderr = '';
            proc.stdout.setEncoding('utf8').on('data', part => {
                if (silent) stdout += part;
                else output.append(part);
            });
            proc.stderr.setEncoding('utf8').on('data', part => {
                stderr = (stderr + part).slice(-2000);
                if (!silent) output.append(part);
            });
            proc.on('error', reject);
            proc.on('close', (code, signal) => {
                if (code === 0 || (args[0] === 'flash' && code === 2)) resolve({code, stdout});
                else reject(Object.assign(new Error(stderr.trim().split('\n').pop() ||
                    `工具退出（${signal || code}）。请查看 STC51 烧录输出。`), {logged: !silent && !!stderr.trim()}));
            });
        });
    }

    async function buildAndFlash(resource) {
        if (!vscode.workspace.isTrusted || busy) return false;
        const editorUri = resource instanceof vscode.Uri ? resource : vscode.window.activeTextEditor?.document.uri;
        busy = true;
        refresh();
        let work;
        try {
            let uri = editorUri;
            if (!isSource(uri)) {
                const [selected] = await vscode.window.showOpenDialog({
                    title: '选择要编译并烧录的 51 源文件',
                    openLabel: '编译并烧录',
                    defaultUri: uri?.scheme === 'file' ? vscode.Uri.file(path.dirname(uri.fsPath)) : undefined,
                    filters: { '51 源文件': ['asm', 'c', 'c51'] },
                    canSelectMany: false, canSelectFiles: true, canSelectFolders: false
                }) ?? [];
                if (!selected) return false;
                uri = selected;
            }
            if (!isSource(uri)) {
                throw new Error('请选择本机的 .c、.c51 或 .asm 源文件。');
            }
            const doc = await vscode.workspace.openTextDocument(uri);
            if (doc.isDirty && !await doc.save()) throw new Error('文件尚未保存。');
            output.clear();
            output.show(true);
            const source = doc.uri.fsPath;
            output.appendLine(`编译 ${source}`);
            work = await fs.mkdtemp(path.join(os.tmpdir(), 'stc51-build-'));
            const image = path.join(work, 'firmware.hex');
            await run(['build', source, image]);
            const storage = context.globalStorageUri.fsPath;
            const key = createHash('sha256').update(source).digest('hex').slice(0, 20);
            const artifactDir = path.join(storage, 'build', key);
            await fs.mkdir(artifactDir, {recursive: true});
            const artifact = path.join(artifactDir, path.parse(source).name + '.hex');
            const staging = artifact + '.' + path.basename(work);
            await fs.copyFile(image, staging);
            await fs.rename(staging, artifact);
            output.appendLine(`HEX 文件：${artifact}`);

            const ports = JSON.parse((await run(['ports'], true)).stdout);
            if (!ports.length) throw new Error('编译已完成。未检测到 CH340，请检查 USB 下载口和数据线。');
            let device = ports[0];
            if (ports.length > 1) {
                const pick = await vscode.window.showQuickPick(
                    ports.map(d => ({label: d.port, description: d.location, device: d})),
                    {title: '选择本次烧录的 CH340 下载口'}
                );
                if (!pick) { output.appendLine('已取消选择串口。'); return false; }
                device = pick.device;
            }
            output.appendLine(`下载口：${device.port}，2400 波特。写入前校验目标芯片 ID。`);
            const {code} = await run(['flash', image, JSON.stringify(device), storage]);
            if (code === 2) void vscode.window.showWarningMessage('STC51 写入校验通过，尚未读到示例串口输出。');
            else void vscode.window.showInformationMessage('STC51 编译、烧录及写入校验完成。');
            return true;
        } catch (error) {
            if (!error.logged) output.appendLine(String(error.message));
            void vscode.window.showErrorMessage(error.message);
            return false;
        } finally {
            busy = false;
            refresh();
            if (work) await fs.rm(work, {recursive: true, force: true}).catch(() => {});
        }
    }

    context.subscriptions.push(output, button, vscode.commands.registerCommand(command, buildAndFlash),
        vscode.window.onDidChangeActiveTextEditor(refresh),
        vscode.workspace.onDidChangeConfiguration(refresh),
        vscode.workspace.onDidChangeWorkspaceFolders(refresh));
    refresh();
}

module.exports = { activate };

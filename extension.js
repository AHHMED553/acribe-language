const vscode = require('vscode');

function activate(context) {
  console.log('Acribe extension is now active!');

  let runCommand = vscode.commands.registerCommand('acribe.run', function () {
    const editor = vscode.window.activeTextEditor;

    if (!editor) {
      vscode.window.showErrorMessage('لا يوجد ملف مفتوح');
      return;
    }

    const filePath = editor.document.uri.fsPath;

    if (!filePath.toLowerCase().endsWith('.ac')) {
      vscode.window.showErrorMessage('هذا الأمر يعمل فقط مع ملفات .ac');
      return;
    }

    // ========== غيّر هذا المسار إلى مكان acribe.py عندك ==========
    const interpreterPath = "C:\\acribe\\acribe.py";
    // ==========================================================

    const terminal = vscode.window.createTerminal("Acribe Run");
    terminal.show();
    terminal.sendText(`python "${interpreterPath}" "${filePath}"`);
  });

  context.subscriptions.push(runCommand);
}

function deactivate() {}

module.exports = {
  activate,
  deactivate
};
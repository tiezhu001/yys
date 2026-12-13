using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;

namespace OASLauncher
{
    internal static class Program
    {
        [STAThread]
        private static int Main(string[] args)
        {
            try
            {
                string appDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\', '/');
                string pythonw = Path.Combine(appDir, "runtime", "pythonw.exe");
                string python = Path.Combine(appDir, "runtime", "python.exe");
                string entryScript = Path.Combine(appDir, "desktop_app.py");

                string runner = File.Exists(pythonw) ? pythonw : python;
                if (!File.Exists(runner))
                {
                    MessageBox.Show(
                        "未找到内置 Python 运行时：\n" + pythonw + "\n\n请重新运行 OAS 安装程序修复。",
                        "OAS 启动失败",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );
                    return 1;
                }

                if (!File.Exists(entryScript))
                {
                    MessageBox.Show(
                        "未找到程序入口文件：\n" + entryScript,
                        "OAS 启动失败",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );
                    return 1;
                }

                StringBuilder argBuilder = new StringBuilder();
                argBuilder.Append('"').Append(entryScript).Append('"');
                foreach (string arg in args)
                {
                    argBuilder.Append(' ');
                    if (arg.IndexOfAny(new[] { ' ', '\t', '"' }) >= 0)
                    {
                        argBuilder.Append('"').Append(arg.Replace("\"", "\\\"")).Append('"');
                    }
                    else
                    {
                        argBuilder.Append(arg);
                    }
                }

                ProcessStartInfo psi = new ProcessStartInfo
                {
                    FileName = runner,
                    Arguments = argBuilder.ToString(),
                    WorkingDirectory = appDir,
                    UseShellExecute = false,
                    CreateNoWindow = true
                };
                psi.EnvironmentVariables["OAS_WORK_DIR"] = appDir;
                psi.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
                psi.EnvironmentVariables["PYTHONUTF8"] = "1";

                Process.Start(psi);
                return 0;
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "启动 OAS 时发生异常：\n" + ex.Message,
                    "OAS 启动失败",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return 1;
            }
        }
    }
}

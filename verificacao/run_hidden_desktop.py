"""Roda um comando (driver de teste) num desktop virtual oculto do Windows.

Uso:
    python isolated_run.py <script.py> [argumentos...]

- Cria um desktop Win32 oculto (CreateDesktopW) e executa o processo lá via
  CreateProcessW com STARTUPINFO.lpDesktop; as janelas Tk não aparecem no
  desktop interativo do usuário, não roubam foco e não usam mouse/teclado reais.
- Saída (stdout+stderr) é redirecionada para um arquivo temporário e ecoada.
- Código de saída do processo é propagado.
- Segurança: não toca em arquivos do projeto; apenas executa o script pedido.
"""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import tempfile
import time

k32 = ctypes.windll.kernel32
u32 = ctypes.windll.user32


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("lpReserved", wt.LPWSTR), ("lpDesktop", wt.LPWSTR), ("lpTitle", wt.LPWSTR),
        ("dwX", wt.DWORD), ("dwY", wt.DWORD), ("dwXSize", wt.DWORD), ("dwYSize", wt.DWORD),
        ("dwXCountChars", wt.DWORD), ("dwYCountChars", wt.DWORD), ("dwFillAttribute", wt.DWORD),
        ("dwFlags", wt.DWORD), ("wShowWindow", wt.WORD), ("cbReserved2", wt.WORD),
        ("lpReserved2", ctypes.c_void_p), ("hStdInput", wt.HANDLE), ("hStdOutput", wt.HANDLE),
        ("hStdError", wt.HANDLE),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wt.HANDLE), ("hThread", wt.HANDLE),
                ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD)]


class SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("nLength", wt.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p),
                ("bInheritHandle", wt.BOOL)]


DESKTOP_ALL_ACCESS = 0x000F01FF
CREATE_UNICODE_ENVIRONMENT = 0x00000400


def run_hidden_desktop(script, args, timeout=900):
    script_abs = os.path.abspath(script)
    workdir = os.path.dirname(script_abs)
    out_path = os.path.join(tempfile.gettempdir(), "mcnx_isolated_%d.txt" % os.getpid())
    try:
        os.unlink(out_path)
    except OSError:
        pass
    py = sys.executable
    # cmd apenas para redirecionar stdout/stderr; roda no desktop oculto
    inner = '"%s" "%s"' % (py, script_abs)
    if args:
        inner += " " + " ".join('"%s"' % a if " " in a else a for a in args)
    cmdline = 'cmd.exe /d /c "%s > "%s" 2>&1"' % (inner, out_path)
    desk_name = "MCNX_Test_%d_%d" % (os.getpid(), int(time.time()))
    sa = SECURITY_ATTRIBUTES()
    sa.nLength = ctypes.sizeof(sa)
    sa.bInheritHandle = False
    hdesk = u32.CreateDesktopW(desk_name, None, None, 0, DESKTOP_ALL_ACCESS, ctypes.byref(sa))
    if not hdesk:
        raise OSError("CreateDesktopW failed: %d" % k32.GetLastError())
    si = STARTUPINFOW()
    si.cb = ctypes.sizeof(si)
    si.lpDesktop = desk_name
    pi = PROCESS_INFORMATION()
    buf = ctypes.create_unicode_buffer(cmdline)
    ok = k32.CreateProcessW(None, buf, None, None, False, CREATE_UNICODE_ENVIRONMENT,
                            None, workdir, ctypes.byref(si), ctypes.byref(pi))
    if not ok:
        err = k32.GetLastError()
        u32.CloseDesktop(hdesk)
        raise OSError("CreateProcessW failed: %d" % err)
    wait = k32.WaitForSingleObject(pi.hProcess, int(timeout * 1000))
    code = 99
    if wait == 0:
        ec = wt.DWORD()
        k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(ec))
        code = ec.value
    else:
        k32.TerminateProcess(pi.hProcess, 99)
    k32.CloseHandle(pi.hThread)
    k32.CloseHandle(pi.hProcess)
    u32.CloseDesktop(hdesk)
    output = ""
    try:
        with open(out_path, "r", encoding="utf-8", errors="replace") as fh:
            output = fh.read()
    except OSError:
        pass
    try:
        os.unlink(out_path)
    except OSError:
        pass
    return code, wait, output


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("uso: python isolated_run.py <script.py> [args...]")
        sys.exit(2)
    code, wait, out = run_hidden_desktop(sys.argv[1], sys.argv[2:])
    if out:
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
        sys.stdout.write(out)
        sys.stdout.flush()
    print("\n[isolated_run] exit=%s wait=%s" % (code, wait))
    sys.exit(code)

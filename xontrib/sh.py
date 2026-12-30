"""Paste and run commands from bash, zsh, fish, tcsh in xonsh shell. """

import os
import shlex
import tempfile

from shutil import which


# Utility
_PENDING_ENV_SYNC = []
_LAST_CMD = ""
_LAST_RESULT = ""

# Format strings expect {cmd}, {pre}, {post}, and {rc}.
_SHELL_EXIT_WRAPPERS = {
        'sh': (
        'env > {pre};'
        ' {{ {cmd}; rc=$?; }};'
        ' env > {post};'
        ' printf "%s\\n" "$rc" > {rc};'
        ' exit "$rc"'
    ),
    'fish': (
        'env > {pre};'
        ' begin; {cmd}; end;'
        ' set -l rc $status;'
        ' env > {post};'
        ' printf "%s\\n" "$rc" > {rc};'
        ' exit $rc'
    ),
}


def _env_lines_to_dict(path):
    data = {}
    if not os.path.exists(path):
        return data
    with open(path, 'r', encoding='utf-8', errors='replace') as fh:
        for line in fh:
            if '=' in line:
                k, v = line.rstrip('\r\n').split('=', 1)
                data[k] = v
    return data


def _make_temp_path(prefix):
    fd, path = tempfile.mkstemp(prefix=prefix)
    os.close(fd)
    return path


def _read_rc(rc_path):
    if not rc_path or not os.path.exists(rc_path):
        return None
    try:
        with open(rc_path, 'r', encoding='utf-8') as fh:
            raw = fh.read().strip()
        return int(raw) if raw else None
    except (OSError, ValueError):
        return None


def _should_apply_post_env(rc, has_rc_file, post_exists):
    if not post_exists:
        return False
    # If the shell had no exit-wrapper (no rc file).
    if not has_rc_file:
        return False
    # Return code unavailable (e.g., crashed/truncated rc file).
    if rc is None:
        return False
    return rc == 0


def _wrap_with_env_files(shell, cmd_flag, shell_cmd):
    sh_like = ('sh', 'bash', 'zsh', 'dash', 'ash', 'ksh')
    if shell in sh_like:
        tmpl = _SHELL_EXIT_WRAPPERS.get('sh')
    else:
        tmpl = _SHELL_EXIT_WRAPPERS.get(shell)
    if not tmpl:
        return f'{shell} {cmd_flag} @({repr(shell_cmd)})'

    pre_path = _make_temp_path('xontrib_sh_pre_')
    post_path = _make_temp_path('xontrib_sh_post_')
    rc_path = _make_temp_path('xontrib_sh_rc_')

    wrapped = tmpl.format(
        cmd=shell_cmd,
        pre=shlex.quote(pre_path),
        post=shlex.quote(post_path),
        rc=shlex.quote(rc_path),
    )
    _PENDING_ENV_SYNC.append((pre_path, post_path, rc_path))
    return f'{shell} {cmd_flag} @({repr(wrapped)})'


@events.on_postcommand
def _xontrib_sh_sync_env(**kw):
    if not _PENDING_ENV_SYNC:
        return
    pre_path, post_path, rc_path = _PENDING_ENV_SYNC.pop(0)
    try:
        has_rc_file = os.path.exists(rc_path)
        rc = _read_rc(rc_path) if has_rc_file else None
        if not _should_apply_post_env(
            rc, has_rc_file, os.path.exists(post_path)
        ):
            return

        pre_env = _env_lines_to_dict(pre_path)
        post_env = _env_lines_to_dict(post_path)
        for k, v in post_env.items():
            if pre_env.get(k) != v:
                __xonsh__.env[k] = v
        for k in pre_env:
            if k not in post_env and k in __xonsh__.env:
                del __xonsh__.env[k]
    finally:
        for p in (pre_path, post_path, rc_path):
            try:
                os.unlink(p)
            except OSError:
                pass
# End of Utility


def parse_shells_env(shells_env):
    if isinstance(shells_env, str):
        if '[' in shells_env: # string representation of a list
            return shells_env.strip('[]').replace("'", "").split(',')
        return [shells_env.replace("'", "")] #single shell
    return list(shells_env)

_shells = parse_shells_env(__xonsh__.env.get('XONTRIB_SH_SHELLS', ['bash', 'sh']))
_bash_win = 'bash.exe'
_installed_shells = []
_match_first_char = __xonsh__.env.get('XONTRIB_SH_MATCHFIRST', True)
_match_full_name = __xonsh__.env.get('XONTRIB_SH_MATCHFULL', True)
_disable_env_sync = __xonsh__.env.get('XONTRIB_SH_DISABLE_ENV_SYNC', False)
_shells_without_syntax_check = ['pwsh', 'powershell', 'cmd', 'nu']

@events.on_transform_command
def _xontrib_sh(cmd, **kw):
    global _LAST_RESULT, _LAST_CMD

    if _LAST_CMD == cmd:
        return _LAST_RESULT
    cmd_flag = '-c' # *sh flag to execute the specified commands, change to '/C' for cmd

    if len(cmd) > 2 and cmd.startswith('! '):
        if not _installed_shells:
            for s in _shells:
                exists = which(s)
                if exists:
                    if not exists.lower().endswith(_bash_win):
                        _installed_shells.append(s.rstrip('.exe').lower())
        if not _installed_shells:
            ret_val = "xontrib-sh: No known shell is installed: " \
                + ", ".join(map(str, _shells))
            return f'echo @({repr(ret_val)})'

        shell_cmd = cmd[1:].strip()

        if not shell_cmd:
            return cmd

        first_compatible_shell = None
        check_output_all = ''
        if len(_shells) == 1:   # skip syntax check for a single shell
            if _installed_shells[0] == 'cmd':
                cmd_flag = '/C'
            return f'{_installed_shells[0]} {cmd_flag} @({repr(shell_cmd)})'
        for s in _installed_shells:
            if s in _shells_without_syntax_check:  # skip shells that don't have a syntax check
                continue
            check_output = __xonsh__.subproc_captured_stdout([s, '-nc', shell_cmd, '2>&1']).strip()
            if check_output == '':
                first_compatible_shell = s
                break
            check_output_all += f'\n\n{s}:\n\n{check_output}'

        if first_compatible_shell:

            if _disable_env_sync:
                return f'{first_compatible_shell} {cmd_flag} @({repr(shell_cmd)})'
            else:
                _LAST_CMD = cmd
                _LAST_RESULT = _wrap_with_env_files(
                    first_compatible_shell, cmd_flag, shell_cmd
                )
                return _LAST_RESULT
        else:
            return f'echo @({repr(check_output_all.lstrip())})'
    elif len(cmd) > 3 and cmd.startswith('!')\
                  and not cmd.startswith('![')\
                  and not cmd.startswith('!('):
        first_compatible_shell = None
        if _match_first_char:
            for shell in _shells:
                if cmd.startswith('!' + shell[0] + ' '):
                    exists = which(shell)
                    if exists:
                        if not exists.lower().endswith(_bash_win):
                            first_compatible_shell = shell
                    break
        if _match_full_name:
            for shell in _shells:
                if cmd.startswith('!' + shell + ' '):
                    exists = which(shell)
                    if exists:
                        if not exists.lower().endswith(_bash_win):
                            first_compatible_shell = shell
                    break

        shell_cmd = cmd[cmd.find(' '):].strip()

        if not shell_cmd:
            return cmd

        if first_compatible_shell:
            if first_compatible_shell == 'cmd':
                cmd_flag = '/C'
            if _disable_env_sync:
                return f"{first_compatible_shell} {cmd_flag} @({repr(shell_cmd)})"
            else:
                _LAST_CMD = cmd
                _LAST_RESULT = _wrap_with_env_files(
                    first_compatible_shell, cmd_flag, shell_cmd
                )
                return _LAST_RESULT
        else:
            ret_val = "xontrib-sh: '" + cmd[1:cmd.find(" ")] + "'" \
                + " is not matching any known shell" \
                + " (or a matching shell isn't installed): " \
                + ", ".join(map(str, _shells))
            return f'echo @({repr(ret_val)})'

    return cmd

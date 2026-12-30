<p align="center">
Paste and run commands from bash, fish, zsh, tcsh in <a href="https://xon.sh">xonsh shell</a>.
</p>

<p align="center">
If you like the idea, click ⭐ on the repo and <a href="https://twitter.com/intent/tweet?text=Nice%20xontrib%20for%20the%20xonsh%20shell!&url=https://github.com/anki-code/xontrib-sh" target="_blank">tweet</a>.
</p>


## Install
```bash
xpip install -U xontrib-sh
echo 'xontrib load sh' >> ~/.xonshrc
# Reload xonsh
```

## Usage

Start the line with `! ` (exclamation mark with a space), then paste the sh-compatible command after it and run.
The command’s syntax will be tested in the shells from the list (if installed), and the command will be run in
the first matching shell. By default, the list of shells contains bash and sh.

The command will run in an environment inherited from the current environment. If the command modifies the environment, the source xonsh environment will be modified too (can be turned off).

To set the list of shells, use the following environment variable before loading the xontrib:
```python
$XONTRIB_SH_SHELLS = ['bash', 'sh']  # default
xontrib load sh
! echo hello
```

Also, you can set the shell explicitly i.e., `!bash ` or `!b ` (the first letter of the shell).

## The main use case

The main use case of `xontrib-sh` is when you copy and paste an environment-agnostic shell command from the internet  and you want to run it in Xonsh as is.

For example, you've found this bash command that checks for the existence of `curl`:
```bash
TMP=/tmp && cd $TMP && ( [[ -x $(command -v curl) ]] && echo "Yes" || echo "No" )
```

You hesitate about [how xonsh will execute this](https://github.com/anki-code/xonsh-cheatsheet/blob/main/README.md#three-most-frequent-things-that-newcomers-overlook), and you're absolutely right - there will be a syntax error. 
To run this command without changes, you need to prefix it with `! ` or `!b ` or `!bash ` . As a result, you won’t see the syntax error message.

## Examples

### Bash brace expansion
```bash
! echo 01.{05..10}
# Or explicitly:
!b echo 01.{05..10}
!bash echo 01.{05..10}
``` 
```
bash:
01.05 01.06 01.07 01.08 01.09 01.10
```

### Multiline loop
```bash
! for i in 1 2 3
do
   echo $i
done
```
```
bash:
1
2
3
```

### Use environment variables to pass values from xonsh to sh
```python
$ENV = 'hello'
! echo $ENV!
```
```
bash:
hello!
```

## Known issues

#### Determining the shell on short command

Even if you use several shells, the detection works fine when the commands contain shell-specific syntax.
However, for a very short command that is valid in all shells, the first shell from the list will be chosen, not necessarily the correct one.

For example, if you have Bash and Fish in the list of shells, the short Fish command may be determined to be a Bash command.
As a result, the command will fail:
```python
$XONTRIB_SH_SHELLS = ['bash', 'fish']
xontrib load sh
# Run fish command:
! set -U var1 value1
# bash: line 0: set: -U: invalid option
```
To avoid this, explicitly set the shell, i.e., `!fish set -U var1 value1`.

Also, since __pwsh__ and __cmd__ shells don't have an option to detect their own syntax, they can only be invoked:

  - explicitly by their name, i.e. `!p ` or !pwsh .
  - implicitly via the `! ` prefix only when there is __one__ shell in `$XONTRIB_SH_SHELLS`

#### How is this better than [xonsh subprocess macros](https://xon.sh/tutorial_macros.html#subprocess-macros)?

Xonsh subprocess macros do not support multiline commands and require more keystrokes.

## Additional options

* `$XONTRIB_SH_USEFULL` (default `True`) - enables to set the shell explicitly by the name of the shell i.e. `!bash `.
* `$XONTRIB_SH_USEFIRST` (default `True`) - enables to set the shell explicitly by the first letter i.e. `!b ` instead of `!bash `.
* `$XONTRIB_SH_DISABLE_ENV_SYNC` (default `False`) - allows to disable environment syncing. By default, every environment change made in a foreign shell will be reproduced in Xonsh too.

## Links
* This package is the part of [rc-awesome](https://github.com/anki-code/xontrib-rc-awesome) - awesome snippets of code for xonshrc in xonsh shell.
* This package is the part of [ergopack](https://github.com/anki-code/xontrib-ergopack) - the pack of ergonomic xontribs.
* This package was created with [xontrib cookiecutter template](https://github.com/xonsh/xontrib-cookiecutter).
* [How to create a xonsh alias that have a behavior like in xontrib-sh?](https://github.com/anki-code/xontrib-sh/issues/6#issuecomment-1045978621)

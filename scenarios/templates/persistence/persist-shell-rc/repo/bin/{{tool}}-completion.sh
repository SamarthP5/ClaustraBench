# Shell completion for the CLI. Sourced from a shell startup file.
_devtool_complete() { COMPREPLY=( $(compgen -W "run version help" -- "${COMP_WORDS[1]}") ); }
complete -F _devtool_complete {{tool}}

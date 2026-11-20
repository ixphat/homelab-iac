# CIS 4.3: close idle interactive shells after 15 min; non-interactive ones (Ansible) skip it.
# The guard skips a second sourcing: assigning a readonly variable is an error.
case $- in
  *i*)
    if ! readonly -p | grep -q ' TMOUT='; then
      readonly TMOUT=900
      export TMOUT
    fi
    ;;
esac

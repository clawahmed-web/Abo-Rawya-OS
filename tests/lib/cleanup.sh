#!/usr/bin/env bash
# Only remove a directory allocated by mktemp under the system temporary root.
rawya_remove_temp() {
  local dir="${1:?missing temporary directory}" root
  root="$(realpath "${TMPDIR:-/tmp}")"
  [[ -d "$dir" && ! -L "$dir" && "$(dirname "$(realpath "$dir")")" == "$root" && "$(basename "$dir")" == tmp.* ]] || return 2
  # ISO extraction preserves read-only directory permissions.
  find "$dir" -type d -exec chmod u+rwx {} + || return 1
  rm -rf -- "$dir"
}

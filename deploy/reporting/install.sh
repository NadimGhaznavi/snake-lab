#!/bin/bash
# Neuromancer development instance, with the dedicated schema on local disk.
set -euo pipefail
test "$(hostname -s)" = neuromancer
test "$(id -u)" = 0
umask 077
cd "$(dirname "$0")/../.."
app=${1:?Supply the locally loaded Snake Lab image ID}
[[ $app =~ ^sha256:[a-f0-9]{64}$ ]]
db=$(cat deploy/reporting/database.image)
podman image exists "$app"
podman image exists "$db"
base=/usr/local/lib/snakelab4-report
state=/var/lib/snakelab4-report
units=/etc/systemd/system
if [[ -d $state && ! -f $state/installed ]]; then
    echo "Existing or incomplete installation. Review the private state before proceeding." >&2
    exit 1
fi
if getent passwd 65531 >/dev/null || getent passwd 65532 >/dev/null; then
    echo 'Reporting UID already assigned on this host' >&2
    exit 1
fi
uid=$(id -u nadim)
gid=$(id -g nadim)
install -d -m 755 "$base" "$base/prototypes" "$base/prototypes/reporting"
install -m 644 prototypes/reporting/queue.py "$base/prototypes/reporting/"
install -m 644 deploy/reporting/{worker.py,database.image} "$base/"
install -m 755 deploy/reporting/{run,ready} scripts/services "$base/"
install -m 755 deploy/reporting/mcp /usr/local/bin/snakelab4-mcp
install -m 755 deploy/reporting/worker /usr/local/bin/snakelab4-worker
printf '%s\n' "$app" > "$base/application.id"
printf '%s\n' "$app" > "$base/worker.id"
printf 'CLIENT_GID=%s\n' "$gid" > "$base/images"
install -m 644 deploy/reporting/snakelab4-*.service "$units/"
# Resolve the authorized SSH identity now. Socket startup precedes network identity services.
sed "s/^SocketUser=.*/SocketUser=$uid/" deploy/reporting/snakelab4-worker.socket > "$units/snakelab4-worker.socket"
chmod 644 "$units/snakelab4-worker.socket"
for role in ingest mcp; do
    dir="$units/snakelab4-report@$role.service.d"
    install -d -m 755 "$dir"
    printf '[Unit]\nAfter=snakelab4-report@db.service\nWants=snakelab4-report@db.service\n' > "$dir/database.conf"
    chmod 644 "$dir/database.conf"
done
systemctl daemon-reload
if [[ ! -e $state/installed ]]; then
    install -d -m 711 "$state"
    install -d -o 65531 -g 65531 -m 700 "$state/data"
    install -d -o 65532 -g 65532 -m 700 "$state/queue" "$state/queue/"{pending,archive,rejected}
    podman run --rm --pull=never --network=none --read-only --cap-drop=all --user=999:999 \
        --uidmap=0:0:1 --uidmap=999:65531:1 --gidmap=0:0:1 --gidmap=999:65531:1 \
        -v "$state/data:/var/lib/mysql" --entrypoint /usr/bin/setpriv "$db" --no-new-privs \
        /usr/bin/mariadb-install-db --no-defaults --datadir=/var/lib/mysql --skip-test-db \
        --auth-root-authentication-method=socket --auth-root-socket-user=mysql --skip-name-resolve
    systemctl start snakelab4-report@db
    python3 -IB deploy/reporting/initialize.py
    touch "$state/installed"
else
    systemctl restart snakelab4-worker.socket
    systemctl restart snakelab4-report@db snakelab4-report@ingest snakelab4-report@mcp
fi
systemctl enable snakelab4-report@{db,ingest,mcp}.service snakelab4-worker.socket
"$base/services" start

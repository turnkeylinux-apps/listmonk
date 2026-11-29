#!/usr/bin/python3
"""Check the helper's unprivileged local-socket query in a disposable guest."""

import importlib.machinery
import importlib.util
import os
from pathlib import Path


path = Path(__file__).resolve().parents[1] / 'overlay/usr/lib/inithooks/bin/listmonk-setup'
loader = importlib.machinery.SourceFileLoader('listmonk_setup_real_psql', str(path))
spec = importlib.util.spec_from_loader(loader.name, loader)
module = importlib.util.module_from_spec(spec)
loader.exec_module(module)

# Synthetic values model the firstboot environment; the helper must not pass
# them to the postgres subprocess.
os.environ.update(ROOT_PASS='root_sentinel', DB_PASS='db_sentinel', HUB_APIKEY='hub_sentinel')
assert module.psql('postgres', 'SELECT current_user;') == 'postgres'
assert module.psql('postgres', 'SELECT 7;') == '7'
print('REAL_POSTGRES_LOCAL_PEER_QUERY=PASS')

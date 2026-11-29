# Listmonk firstboot prototype evidence

## PostgreSQL and installer privilege boundary

On 29 November 2026, a credential-free disposable Debian Bookworm sandbox
tested the firstboot hook with synthetic `ROOT_PASS`, `DB_PASS` and
`HUB_APIKEY` values. Actual privilege-dropped `postgres` and `listmonk`
processes recorded that none of those variables was present; their database
and installer commands were fixture stubs. In the same sandbox, Debian
PostgreSQL 15 accepted real local peer-authenticated queries through the
changed helper. Eighteen focused tests and the real dialog PTY test passed
again. This does not establish a Trixie PostgreSQL 17 install or built-image
acceptance. The sandbox and its synthetic credentials were removed.

The helper, hook, focused setup tests, hook tests, privilege-boundary fixture,
real PostgreSQL fixture and dialog fixture SHA-256 values, respectively:

```text
f275754a210d97b00f149036094c5114f56448240b97cdfd29cd2fa26421f76e
74171fde5e523db858fcbdee84bf7e331201f959fb14c321fa03503d1dd62ad9
02218152d19d625b33db0b12ad57c11d15e54481948c1a2491e1578241cd91ab
7e935fed3b2aab682e7f13457a72c6ee93299ad6ba50dd75af6cf3df60d09a1c
192ca120e6bde5f00300a45d3d76cdf0911a038f5650730186b3c01c55a158ab
7449faa29e100556b08eb79ccb92217f40ce0df0e4a37ae0351fe5fbf346834a
ccac71707a3067600a81131c0361958d6a48b8c9ecaa91eea18d3fe4fb0f2a3c
```

Retained logs are in `/home/z/projects/turnkey-release-state/qa-listmonk-candidate-build/`:
`firstboot-focused-tests-v2.log`, `privilege-boundary-v2.log`, `real-psql.log`
and `real-dialog-pty-v2.log`.

## Generated headless setup and interactive terminal

On 29 November 2026, a credential-free Debian Bookworm LibreSBX sandbox ran
17 focused tests against the changed helper and real firstboot hook. They
covered generated-placeholder deferral, explicit and edited preseeds,
noninteractive missing values, terminal preservation, setup retry and
provisioning-environment isolation. A separate pseudo-terminal fixture drove
the actual Debian `dialog` and inithooks dialog wrapper through password,
confirmation, address and email prompts; the database operation was stubbed.
Both runs exited 0. The dialog fixture used Bookworm's `python3-dialog` 3.5.1,
so the actual Trixie image and first SSH still require acceptance. Synthetic
credentials only were used. Retained logs and source hashes are in
`/home/z/projects/turnkey-release-state/qa-listmonk-candidate-build/` as
`firstboot-focused-tests.log` and `real-dialog-pty.log`.

The exact tested helper, hook and focused fixture SHA-256 values, respectively:

```text
e910681413d439575a5895469cbcba98fb709266647c9f9d1b78c345ce98ef1f
74171fde5e523db858fcbdee84bf7e331201f959fb14c321fa03503d1dd62ad9
f186ceadf2ec4340ae972f7b80191187bf2e80dbbe47415b46bcb72e6a20bb8f
7e935fed3b2aab682e7f13457a72c6ee93299ad6ba50dd75af6cf3df60d09a1c
ccac71707a3067600a81131c0361958d6a48b8c9ecaa91eea18d3fe4fb0f2a3c
```

On 27 November 2026, a disposable Debian 13 container in LibreSBX ran
`tests/live-firstboot.sh` with PostgreSQL 17, nginx, Python and the official
Listmonk 6.2.0 Linux amd64 binary. The binary archive matched upstream's
published SHA-256
`ce78c89d8aac0df3ffe0e110b008e7bb5dae13e6ad0c57b43aa7094971e8698e`.

The fixture returned PASS after checking HTTP-to-HTTPS redirection, the 503
readiness gate, preservation of an unexpected existing database, retry after a
partial staging database, unique administrator creation, configured public URL
and local SMTP host, and the initialized login page. Six Python unit tests and
shell syntax checks also passed. The container was removed; the sandbox's
Docker filesystem returned to its prior 642 MiB free.

The tested firstboot helper SHA-256 was
`65d98ee79d88fe565c30f282bb3dfa277e6af402bb51431648fd4aad95536e47`.
The tested nginx site and proxy SHA-256 values were respectively
`9b99ef5fa62c87fff1aaae03038026c6f88172fc159d3cefdff5cb7d51b04ee8`
and `2d6a243f905cd3ea4756059be78f37ffaa48702f104e4051b10c64963e895a69`.
The tested live fixture SHA-256 was
`2cb19ba6bed59d68ca718c2e17f62ae41e22bbede18140ac1d5d830237df79c5`.

The fixture stubbed systemd and used a self-signed test certificate. It did
not build a TurnKey image, test real firstboot reboot or remote access, submit
mail, inspect a browser session, or exercise Hub, backup, restore or upgrade.
The source still needs the owner-facing email readiness and capacity journey,
a supported update path, a backup profile, independent review and image-level
acceptance. The published artifact digest establishes byte integrity against
publisher metadata; independent authenticity verification remains open.

## Shared nginx and start retry follow-up

On 27 November 2026, the revised fixture ran in a fresh disposable Debian 13
container with the actual TurnKey `tkl-default` nginx site enabled first.
The app's `conf.d/main` removed that default and enabled the Listmonk site.
With `Host: lists.example.org`, HTTP redirected to HTTPS and HTTPS returned 503
until setup. An intentional service-start failure left the verified database
and readiness marker intact. Retrying setup started the real Listmonk process
and reached its login page; a subsequent simulated stopped-service retry did the
same. PostgreSQL database preservation and interrupted staging retry also
passed. Eight unit tests and shell syntax checks passed.

The fixture used a systemd stub and a self-signed test certificate; it did not
perform an actual reboot or a TurnKey image build. The disposable container was
removed and Docker storage returned to 642 MiB free. SHA-256 values for the
revised firstboot helper, nginx site, proxy, build configuration, fixture and
shared `tkl-default`, in that order, were:

```text
312d675f316406a7f6762f6daea2e27083ebd167d2bae91951b4780bc3e37932
12909eb9384153951adc66db5b0f76596cfbe8456edde3892b21e149d7c7c173
2d6a243f905cd3ea4756059be78f37ffaa48702f104e4051b10c64963e895a69
d712744965f760ddcde170536e178e9ed7362a09e265485716760e59b12c2fe7
51b5913bf88c5138792ccafe35a54c048005adb286f5f260b09453d47479553b
8d1ad1246112152a7ce570ad01aea93b953cae8c6b5513a9cc354260cce9fbcc
```

## Local campaign journey

On 27 November 2026, a fresh disposable Debian 13 container in LibreSBX ran
the fixture with the official Listmonk binary, PostgreSQL, nginx and Debian's
`python3-aiosmtpd` package. Through HTTPS with a self-signed fixture
certificate, an administrator logged in, created a list and synthetic
subscriber, previewed and sent a campaign, and the loopback SMTP sink received
the personalized message. The subscriber opened its unsubscribe link and its
subscription became unsubscribed. The sink accepted only `sink@example.invalid`;
the test checked the only configured SMTP endpoint was `127.0.0.1:25`.
The previous routing and recovery checks, rejection of a whitespace-padded
password, nine unit tests and syntax checks also passed. The capped container
was removed and the Docker filesystem returned to 642 MiB free.

SHA-256 values for the helper, live fixture and campaign journey fixture,
respectively:

```text
c573bceae198b5dec53d0a6d06fd6608763163c96eb70079c2c7086b9c23b8a0
62c3111ec755c6baee227e4c5cccc59c3cd6dda80e97131ca1c6263f05f5420b
c7349e23f9d43d81ee0eb3881898a63cddda6eceb8310927ad8875fa1ec0f479
```

The local sink confirms receipt inside the fixture, not delivery through Hub or
to an external inbox. The fixture used a systemd stub and did not test an image,
real reboot, browser presentation, email integration readiness or capacity,
backup, restore, or updates. Those remain acceptance work.

## Local Postfix campaign journey

On 27 November 2026, a disposable Debian 13 container ran the live firstboot
fixture with PostgreSQL 17, nginx, the verified Listmonk 6.2.0 binary, and
Debian Postfix. The container had only a loopback network interface. It applied
TurnKey's shared `postfix-local` configuration, then used a fixture-only
loopback relay at `127.0.0.1:2525`. Listmonk submitted to Postfix on its
configured `127.0.0.1:25`; the sink accepted only the synthetic address
`sink@example.invalid`. The campaign was personalized, received by that sink,
and its unsubscribe link changed the subscription state. The routing,
firstboot retry and database-preservation checks also passed. The command
exited 0. The test container was removed, its temporary package cache was
deleted, and Docker free space returned to 642 MiB.

The fixture's source and evidence SHA-256 values, in order, are:

```text
tests/campaign-journey.py  28a79d231e30f11f091c81cd7e798ac3e364a4589867cdf1873d9c3ff7fb02a7
tests/live-firstboot.sh     79d9be085a693fff6ed792c8bf8ac259fc3f02fb3e9c4e23eb699e27bee95369
tests/postfix-campaign.sh   cec4b43c7f797e4454ad4a2187965b6bdf5fad0ae18bcb8755bffe483bdc4e0a
shared postfix-local       6a1b72b6e560563beeda8eacc21a930a8fce57b51e5089d0a3863357728d11bc
fixture.log                1aa581fc73bb104ed8493d0816046cccc8452b06058cecae549bf2b512289102
```

The log is retained in sandbox `sbx-turnkey-410fd764949b` at
`/home/agent/listmonk-postfix-evidence/fixture.log`. It was checked for the
synthetic setup password. The relay override and network isolation are test
fixtures. This result does not establish Hub delivery, external inbox receipt,
normal systemd startup, or built-image acceptance.

## Same-version migration and database restore

On 27 November 2026, a network-isolated disposable Debian 13 container reran
the Listmonk 6.2.0 local Postfix campaign fixture with PostgreSQL 17. After the
synthetic campaign and unsubscribe, the test stopped Listmonk, made a custom
PostgreSQL dump, and ran the installed binary's `--upgrade --yes` command as
the app user. Listmonk reported that no migrations were needed, and the
synthetic list remained in the original database. The test restored the dump
into a separate database, pointed the disposable app at it, restarted the app,
and authenticated to read the restored list through its API. The fixture log
reached its final PASS marker. The container and temporary package cache were
removed, and Docker free space returned to 642 MiB. The process exit code was
not separately recorded.

The test inputs and log have these SHA-256 values:

```text
tests/maintenance-journey.sh  6c577f47dc8ae45e912af5d82024ee3dfd3ce872cc515ae033a0f95ff5377124
tests/restored-readback.py    e6ab53737127e33ade7fdfc1051ec7eefdcb7b43226e3c5f2fe4b21e852eff24
tests/live-firstboot.sh       b0f05abc01a2e0717bab87c61e5f587f62a525e43472528d31b0af6ddbac45e7
fixture.log                  4e62b2dd9507d0d6164023d89d46ab8c3b7508d7e257371af8abcbe3f32a3a36
```

The nonsecret log is retained in sandbox `sbx-turnkey-410fd764949b` at
`/home/agent/listmonk-maintenance-evidence/fixture.log`. This exercises a
same-version no-op migration and local database restore. It does not establish
a cross-version upgrade, a genuine TKLBAM profile or provider, upload recovery,
real systemd behavior, or built-image acceptance.

### Additional input provenance

The test mounted the staged repository and support files read-only in its
network-isolated container. After the run, their retained copies had the
following SHA-256 values. These hashes were measured after execution, so they
do not independently prove the staged files were unchanged during the run.

```text
tests/campaign-journey.py                       28a79d231e30f11f091c81cd7e798ac3e364a4589867cdf1873d9c3ff7fb02a7
tests/postfix-campaign.sh                       cec4b43c7f797e4454ad4a2187965b6bdf5fad0ae18bcb8755bffe483bdc4e0a
overlay/usr/lib/inithooks/bin/listmonk-setup    c573bceae198b5dec53d0a6d06fd6608763163c96eb70079c2c7086b9c23b8a0
overlay/etc/listmonk/config.toml                a21a07115e4afca9eec8c5b87fc305c6b7653cb7c13d2314580bf4708ad82bf7
overlay/etc/nginx/sites-available/listmonk      12909eb9384153951adc66db5b0f76596cfbe8456edde3892b21e149d7c7c173
overlay/etc/nginx/include/listmonk-proxy        2d6a243f905cd3ea4756059be78f37ffaa48702f104e4051b10c64963e895a69
conf.d/main                                     d712744965f760ddcde170536e178e9ed7362a09e265485716760e59b12c2fe7
support/postfix-local                           6a1b72b6e560563beeda8eacc21a930a8fce57b51e5089d0a3863357728d11bc
support/tkl-default                             8d1ad1246112152a7ce570ad01aea93b953cae8c6b5513a9cc354260cce9fbcc
support/libinithooks/__init__.py                 7036e680396bddcc5de582cb33a7084dc48b262f3db95619f794bc7611ade043
support/libinithooks/inithooks_cache.py          13ffde8af6b893c1c66fd6cf59aa7ba8d1a3d26587b46bd0a2fcf3ce1589df3a
```

The fixture log records successful verification of the official Listmonk
archive against SHA-256
`ce78c89d8aac0df3ffe0e110b008e7bb5dae13e6ad0c57b43aa7094971e8698e`.
The `listmonk` member of the retained matching archive hashes to
`6d7ad26bf62259338ac5a89873bf26b57fdd74dff4ba4adfb164e18c8b6848b3`.
The Debian image digest and a separate installed-binary hash were not captured
at execution. The retained package-install log is
`/home/agent/listmonk-maintenance-evidence/install.log` in the same sandbox;
its SHA-256 is `587524b10f1fe64aeeb7e06de6623ada2ec190152e78779e19899360c3b292ef`.

## Experimental server image build

On 28 November 2026, a disposable encrypted volume on the existing TKLDev
worker built this uncommitted source snapshot with `make product.iso`, using
turnkey-common local `main` at `3ce3dde8815b42db322f83f4342bcecfde24bcbc`.
The successful systemd build exited 0. The selected source archive SHA-256
was `9eb1b57c27ee8ca768127064582ee987e644f733847e6cbfb42fd5871cc6da93`;
the common archive was
`33d58e429b273956f68630efa8b9c5e6d689cf51ea4d538784329da7f7802390`.
The experimental ISO was 538,968,064 bytes and its SHA-256 was
`7d8aeba26b3c3b3434542afc9c2dfc3ba0d357cc4d999ba28de0f4288f14ccfb`.

Read-only inspection of the finished ISO confirmed the Listmonk service and
nginx site were enabled, and the installed executable and firstboot helper
were root-owned and executable. Their respective SHA-256 values were
`6d7ad26bf62259338ac5a89873bf26b57fdd74dff4ba4adfb164e18c8b6848b3`
and `c573bceae198b5dec53d0a6d06fd6608763163c96eb70079c2c7086b9c23b8a0`.
The official 6.2.0 download passed its pinned archive checksum during build.

The initial staging omitted `plan/main` and failed before package installation;
the retry included it and regenerated the stale Fab plan. A bounded transfer
of the finished ISO stalled and timed out, so only the source archives, hashes
and selected build receipt remain at
`/home/z/projects/turnkey-release-state/qa-listmonk-candidate-build/` and
`sbx-turnkey-410fd764949b:/home/agent/qa-listmonk-build/build-evidence.txt`.
The temporary encrypted volume `vol-0b75795c688fa8598` was unmounted and
deleted, the builder `i-02e1da674da1e95c9` was stopped, and the sandbox key
and partial download were removed.

Proxmox or AMI first boot, Hub app email delivery, a real inbox, reboot and
recovery still need acceptance. Source inspection also shows that missing
first-boot inputs or `APP_DOMAIN=DEFAULT` open interactive dialogs; validate
the supported unattended deployment contract on a real server before relying
on that path.

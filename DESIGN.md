# Listmonk server image draft

Status: an experimental ISO was built and inspected, but was not booted or
accepted. A source-built Proxmox first-use journey remains open.

## User outcome

An owner signs in, creates a list, adds a consenting test subscriber, previews
and sends a campaign, and verifies that the subscriber can unsubscribe. The
same installation retains its lists, settings and uploaded media across a
restart and a supported backup and restore.

## Proposed integration

- Use Listmonk's supported standalone binary with Debian PostgreSQL and a
  local reverse proxy. Run the app as a dedicated unprivileged service user;
  keep its executable and static configuration outside that user's write path.
- Prepare the database and service at build time without retaining production
  data or reusable credentials. First boot must set unique database and admin
  credentials and the actual public address, including Listmonk's stored
  `app.root_url`, before the owner uses subscription links. Test preseeded and
  interactive setup, regeneration, and failed setup recovery. Guard schema
  initialization so a repeated setup does not destroy an existing database;
  keep credentials out of command arguments, logs and image layers.
- Keep Listmonk's backend bound to loopback and its external proxy unavailable
  until first-boot setup has successfully created and verified the unique
  administrator. Persist that readiness state only after success, and ensure
  a failed or interrupted setup stays private across reboot. Provide recovery
  through the supported first-boot interface. Test access from a separate
  unauthenticated client before setup, after a failed setup and reboot, and
  after successful setup. Verify the application port is not directly exposed.
- Put the PostgreSQL database, runtime configuration and media uploads in
  durable locations with a genuine TKLBAM profile. Upgrades must preserve
  these and follow upstream's database-backup and `--upgrade` sequence.
- Configure the initial Listmonk SMTP transport for the local Postfix listener
  on loopback, with the authentication and TLS settings appropriate to that
  local-only connection. The shared TurnKey configuration sets Postfix's
  `inet_interfaces` to localhost, and Hub connection configures Postfix's
  authenticated upstream relay. Verify the actual installed listener and
  Listmonk settings on the candidate; do not expose Postfix as an open relay.
  Configure the app's initial sender consistently with the selected domain.
- When Hub app email delivery is disconnected, pending, paused or unavailable,
  clearly show the owner what action is needed before sending; also support the
  existing manual SMTP path. Preserve a subsequently configured manual SMTP
  choice through reconnect, reboot and reconfiguration unless the owner
  explicitly changes it. Verify the selected mode and connection state instead
  of silently replacing credentials or assuming relay readiness.
- Before a campaign is sent, direct the owner to current account-specific
  allowance, credit balance, pricing and throttling information through the
  supported Hub interface. Do not embed stale prices or claim capacity that
  the account has not verified. Distinguish a message accepted into a local or
  Hub queue from an actual received message. Test temporary relay failures,
  unavailable credit, queue and retry behavior and recovery using controlled
  addresses. Verify accounting for retries of the same accepted message.
  A lost SMTP acknowledgment can leave delivery ambiguous and a retry can
  duplicate a message; make that uncertainty clear during recovery.
- Make that guidance visible in Listmonk at the campaign-send decision. A
  Hub connection status is not a balance or delivery guarantee: link to the
  signed-in Hub email page for the current account allowance, credits and
  prices. Present custom Listmonk SMTP and local Postfix manual SMTP as
  separate routes, and leave both untouched. The shared helper's
  `connection-status --json` reads live Hub connection settings without
  applying them; `status --local --read-only --json` reports the local mail
  preference. Both can fail, so show an unavailable state rather than claiming
  readiness. The helper exposes no account balance in this contract.
- Add equivalent status and recovery entry points in Webmin and Confconsole.
  Confconsole already offers Hub connection, status and test mail, but does
  not identify Listmonk's selected SMTP route or show campaign capacity. A
  Webmin module needs explicit access control and an actual installed-image
  test. Treat these interfaces and the in-app decision point as open work.
  Upstream describes an Admin CSS/JS setting for customization at
  https://github.com/knadh/listmonk/issues/162. Check its behavior in the
  selected version before using it, preserve any owner customizations, and
  test authorization and the actual send screen across viewport sizes.
- Expose the admin UI and subscription routes through HTTPS. Check the
  upstream route guidance before adding any proxy authentication or access
  rules, because public subscription and unsubscribe links must still work.
- Include the app's build source and customization skill under
  `/usr/src/turnkey-listmonk`, with the shared Core skill under
  `/usr/src/turnkey-core`. Record the exact source used in each build and keep
  secrets and user data out of the image.

## Candidate upstream identity

The user has whitelisted the official Listmonk 6.2.0 Linux amd64 release
archive for an isolated QA build. Its published SHA-256 is
`ce78c89d8aac0df3ffe0e110b008e7bb5dae13e6ad0c57b43aa7094971e8698e`.
Verify those bytes before installation and record their provenance. The
upstream release page identifies commit `ef0a758`; resolve the full source
identity when establishing release provenance. Do not use a floating latest
or nightly artifact.

The official Listmonk release is the requested application's own upstream,
not a general approval to install other GitHub projects. Use canonical Debian
repositories for supporting test packages and do not install unrelated
unapproved GitHub software. The release digest is an integrity check tied to
publisher metadata; establish the applicable authenticity and provenance
evidence before adopting the binary.

Listmonk 6.2.0's upstream schema initializes `app.root_url` to
`http://localhost:9000` and includes an example SMTP host and credentials.
Those values need replacement during image setup; they do not establish a
working public address or mail path.

## Evidence required before acceptance

1. Build from reviewed source in an isolated TKLDev environment and record
   image, package and upstream identities. Confirm no build credentials,
   sample passwords, production subscribers or real site identifiers remain.
2. From a clean boot, exercise remote access before setup and after an
   interrupted setup and reboot. Complete setup through the supported
   interface, confirm the unique credentials, and verify remote access is then
   available. Sign in, create a list, subscribe a controlled address, preview
   and send a campaign, receive the message, follow its unsubscribe link, and
   verify the resulting subscriber state. Check public image URLs, app email
   settings, readiness and current capacity information.
3. Restart and repeat a representative action. Back up the database, uploads
   and configuration, restore them to a fresh compatible destination, and
   verify both existing data and the destination's own identity.
4. Exercise the supported update path with a restorable backup and verify
   database migrations, uploads, campaign behavior and mail delivery. Exercise
   disconnected, manually configured and Hub-connected email, temporary
   failure, credit exhaustion and recovery. Confirm manual choices survive
   reconnect and distinguish queue admission from receipt.
5. Record relevant feedback and suitable attribution placement on public
   subscription or campaign archive pages. Do not install attribution as part
   of this work.

The initial test targets the local image journey. Cloud launch, app email
delivery, and other deployment formats need their own applicable evidence.

## Primary references

- [Installation](https://listmonk.app/docs/installation/)
- [Configuration and public routes](https://listmonk.app/docs/configuration/)
- [Upgrade](https://listmonk.app/docs/upgrade/)
- [Upstream 6.2.0 release and assets](https://github.com/knadh/listmonk/releases/tag/v6.2.0)
- [6.2.0 schema defaults](https://github.com/knadh/listmonk/blob/v6.2.0/schema.sql)
- [6.2.0 SMTP transport options](https://github.com/knadh/listmonk/blob/v6.2.0/internal/messenger/email/email.go)
- Existing TurnKey operational reference: `docs/forum-listmonk.md` in the
  TurnKey coordination repository. It describes production services and is
  not evidence that this server image works.
- Shared mail implementation: `conf/turnkey.d/postfix-local` in turnkey-common
  and `bin/turnkey-hub` in inithooks. Hub account allowance and queue behavior
  are described in `docs/appmail.md` in the Hub source.

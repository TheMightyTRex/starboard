[Help centre](../README.md) · Security · how-to
<!-- help: use / security -->

# Choose who can open Starboard

You can let phones and other computers on your home network open Starboard, or let only the server itself
open it. The change takes effect at once, and Starboard shows the addresses that work.

## Before you begin

- You can sign in to Starboard. If not, read [Create your password and sign in](create-your-password.md).
- If you want to turn off access, sign in on the server itself if you can, at `http://127.0.0.1:8095`.
  A phone or another computer loses access as soon as the switch is inactive.

## Steps

1. Go to **Settings**, then **Security**.
2. Find **Who can open the dashboard**.
3. Turn on or off **Phones and other computers on your home network**:
   - Active: phones and other computers on your home network can open the sign-in page, and need your
     password to go further.
   - Inactive: only the computer Starboard runs on can open it.

   ![Settings, Security, Who can open the dashboard, with the switch for phones and other computers (step 3) outlined, with example data](../images/choose-who-can-open-starboard-1-switch.png)

4. If you turned it off, Starboard asks **Turn off access from your home network?** Select
   **Turn off network access** to go ahead, or close the dialog to keep things as they are.

   ![The question Turn off access from your home network?, with Turn off network access (step 4) outlined, with example data](../images/choose-who-can-open-starboard-2-ask.png)

Starboard confirms the change and lists the addresses that open it now: **This computer** and, when the switch
is active, **Phones and other computers**. Each address has a button to copy it.

![The addresses that open Starboard, with the button that copies the address for this computer outlined, with example data](../images/choose-who-can-open-starboard-3-addresses.png)

## Things to note

- Every device needs your password, the server itself too. Starboard never lets a device in because it is
  on your home network or is the server. This is the same on a new install and an existing one.
- A new install opens on your home network, with sign-in for every device. An existing install keeps the
  choice it already has.
- A few addresses answer before you sign in, and each one shows nothing private:
  - the sign-in page, the first password page (which needs the set-up code from the installer) and the
    styles, scripts and icons they load;
  - `/healthz`, which answers `ok` so Docker can tell that Starboard is running;
  - the public API's description at `/api/v1/openapi.json`. Every other public API address needs an API key;
  - the calendar address for Coming up, which has its own private code;
  - channel logos and Pluto TV streams for Jellyfin, only while the Live TV plug-in is active.
- With the switch inactive, Starboard stops listening on your network. Other devices cannot connect at all, not
  even to the sign-in page.
- The installer's `--local-only` option starts Starboard with home network access inactive.
- An API key can never change this setting. Only someone signed in to Starboard can.
- If the page says 'Set by STARBOARD_HOST on the server, so it cannot be changed here', the address is fixed by
  `STARBOARD_HOST` on the server. Remove that setting and restart Starboard to use the switch again.
- Live TV needs this switch active, because Jellyfin must be able to reach Starboard. Read
  [Set up free Live TV in Jellyfin](set-up-live-tv.md).
- This switch is about your home network only. To open Starboard away from home, read
  [Use Starboard away from home safely](../guides/use-starboard-away-from-home.md).

## If it does not work

- **You turned it off from a phone and now cannot get back in:** open Starboard on the server itself at
  `http://127.0.0.1:8095`. Then turn on the switch again.
- **The server has no monitor:** SSH (secure shell) can carry Starboard's port to your own computer. Read
  [Connect to your server from another computer](connect-with-ssh.md) first. Then run this command on your
  own computer, with your user name and the server's address in place of `sam` and `192.168.1.20`:

  ```bash
  ssh -L 8095:127.0.0.1:8095 sam@192.168.1.20
  ```

  While it stays connected, open `http://127.0.0.1:8095` in your own computer's browser. Starboard treats
  you as if you were on the server, so you can turn on the switch again. Enter `exit` in the terminal when you
  have finished.

## Find out more

- [Open Starboard from a phone or another computer](open-from-another-device.md)
- [Starboard does not open](starboard-does-not-open.md)
- [Put Starboard behind a reverse proxy](reverse-proxy.md)
- [Addresses and ports](../basics/addresses-and-ports.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

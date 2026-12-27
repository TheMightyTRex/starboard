[Help centre](../README.md) · Security · how-to
<!-- help: use / security -->

# Put Starboard behind a reverse proxy

A reverse proxy is a program that receives visits to your own web address over HTTPS and passes them on to
Starboard. These settings make Starboard trust the proxy and answer to your address, such as
`https://starboard.example.com`.

This is for people who already run, or are ready to set up, a reverse proxy such as Caddy, nginx or Traefik.
If that is new to you, use a VPN (virtual private network) instead. Read
[Use Starboard away from home safely](../guides/use-starboard-away-from-home.md#step-1-choose-a-way).

## Before you begin

- You have a domain name, and it points at your home internet connection.
- A reverse proxy runs on the server, or on another computer on your home network, and it gets HTTPS
  certificates for your domain.
- You can enter commands on the server and edit a file there. Read
  [The terminal: entering commands](../basics/the-terminal.md).

## Steps

1. On the server, go to the Starboard folder and open the `.env` file in a text editor. For example:

   ```bash
   nano ~/starboard/.env
   ```

2. Find these lines and change them, with your own address in place of `starboard.example.com`:

   ```
   STARBOARD_TRUST_PROXY=1
   STARBOARD_ALLOWED_HOSTS=starboard.example.com
   ```

   `STARBOARD_TRUST_PROXY=1` tells Starboard to believe what the proxy says about the visitor and about
   HTTPS. `STARBOARD_ALLOWED_HOSTS` lists the names Starboard answers to, separated by commas.

   ![The .env file in nano, with the three lines for the proxy (steps 2 and 3) outlined](../images/reverse-proxy-1-env.png)

3. If the proxy runs on another computer, or in its own Docker container, also add its address:

   ```
   STARBOARD_PROXY_ADDRESSES=192.168.1.21
   ```

   Starboard always trusts a proxy on the server itself, so leave this empty in that case.
4. Save the file. In nano, press Ctrl+O, then Enter, then Ctrl+X.
5. Start Starboard again so it reads the new settings. From the Starboard folder, run:

   ```bash
   docker compose up -d
   ```

   If you installed from the ready-made image, there is no `.env` file. Add the same settings to the
   `environment` list in `compose.image.yaml` instead, each on its own line starting with `- `. Then run
   this command from that folder:

   ```bash
   docker compose -f compose.image.yaml up -d
   ```

   ![docker compose up -d starting Starboard again (step 5) outlined](../images/reverse-proxy-2-restart.png)

6. Point your reverse proxy at Starboard on port 8095. With Caddy on the same server, this is the whole
   entry in its Caddyfile:

   ```
   starboard.example.com {
       reverse_proxy 127.0.0.1:8095
   }
   ```

   ![A Caddyfile in nano, with the lines for starboard.example.com (step 6) outlined](../images/reverse-proxy-3-caddy.png)

7. Open `https://starboard.example.com` and sign in.
8. When every address you use for Starboard starts with `https`, go to **Settings**, then **People and access**.
   Turn on **More settings**. Then, under **Sessions**, turn on **Only send the sign-in cookie over HTTPS**.

## Things to note

- Never forward Starboard's port, 8095, straight to the internet from your router. Only the reverse proxy
  should be reachable from outside, and only over HTTPS.
- With 'Only send the sign-in cookie over HTTPS' active, you cannot sign in at a plain `http://` address, such
  as `http://192.168.1.20:8095`. Turn it off again if you still use one.
- Set `STARBOARD_TRUST_PROXY=1` only when a proxy sits in front of Starboard. Otherwise, leave it at `0`.
- To answer to every name under your domain, start the entry with a full stop, such as
  `STARBOARD_ALLOWED_HOSTS=.example.com`.
- Starboard needs home network access active if the proxy runs on another computer. Read
  [Choose who can open Starboard](choose-who-can-open-starboard.md).

## If it does not work

- **"Starboard does not answer to the name":** the address is missing from `STARBOARD_ALLOWED_HOSTS`. Add it
  exactly as it appears in the browser, without `https://`, then repeat step 5.
- **You sign in but are sent back to the sign-in page:** the address starts with `http`. But **Only send the sign-in cookie over HTTPS** is active. Sign in at your `https` address instead. If you still need the plain address, turn
  off the switch in **Settings**, **Security**, under **More settings**.
- **A few wrong passwords lock everyone out, not only one device:** Starboard does not trust the proxy yet. So it
  treats every visit as coming from the proxy. Add the proxy's address to `STARBOARD_PROXY_ADDRESSES`, then repeat
  step 5. The first time an untrusted proxy forwards a request, Starboard also writes one warning with its address in
  the log.

## Find out more

- [Use Starboard away from home safely](../guides/use-starboard-away-from-home.md)
- [Choose who can open Starboard](choose-who-can-open-starboard.md)
- [Addresses and ports](../basics/addresses-and-ports.md)
- [Read the log and report a problem](read-the-log.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

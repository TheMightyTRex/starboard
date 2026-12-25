[Help centre](../README.md) · Apps · how-to
<!-- help: use / apps -->

# Choose a Usenet provider and add it

NZBGet, or SABnzbd if you chose it, downloads from Usenet. Usenet is a worldwide network of discussion groups that
also carries files. To use it, get an account with a Usenet provider, then add the provider's server.

## Before you begin

- Install apps has set up NZBGet or SABnzbd. Read [Install apps with Starboard](install-apps.md).
- You have decided you need Usenet. Torrents through qBittorrent need no account.

## Usenet providers

Ad: these are affiliate links. If you sign up through one, the provider pays a small commission towards
Starboard's development. You pay the same price.

| Provider | Link |
|---|---|
| Newshosting | [Newshosting](https://www.newshosting.com/?a_aid=6aec3d712dec1) |
| Easynews | [Easynews](https://easynews.com/?a_aid=6aec3d712dec1) |
| UsenetServer | [UsenetServer](https://www.usenetserver.com/?a_aid=6aec3d712dec1&a_bid=ef245116) |
| Pure Usenet | [Pure Usenet](https://www.pureusenet.nl/?a_aid=6aec3d712dec1&a_bid=9fa99e6a) |
| XLned | [XLned](https://www.xlned.com/?a_aid=6aec3d712dec1&a_bid=dbc287fb) |

Any provider works with NZBGet and SABnzbd. Compare what each offers on its own site before you choose: how many
connections, how long files are kept (retention) and the price.

## Steps

1. Choose a provider and make an account on its site. Keep the details it gives you: the server address, the
   port, your user name, your password and how many connections you may use.

   ![Settings, Apps and plug-ins, Your apps, with the Usenet providers (step 1) outlined, with example data](../images/choose-a-usenet-provider-1-providers.png)

2. Go to **Settings**, then **Find and download**, and find 'Usenet provider'.
3. Enter the **Server address**, **Port**, **User name**, **Password** and **Connections**. Keep **Encrypted
   connection (recommended)** ticked, with port 563.

   ![Settings, Find and download, Usenet, with Server address and the other details (step 3) outlined, with example data](../images/choose-a-usenet-provider-2-details.png)

4. Select **Test the server**. When it says **It works**, select **Add it to NZBGet** (or **Add it to SABnzbd**).

   ![The Usenet form, with Test the server and Add it to NZBGet (step 4) outlined, with example data](../images/choose-a-usenet-provider-3-test.png)

The Usenet step of Install apps asks for the same details, so you can add the server while you install. Reelix
already sends downloads to NZBGet or SABnzbd, so nothing else needs to change.

## Things to note

- Changing from SABnzbd to NZBGet moves your servers across. Read
  [Change your install](change-your-install.md#how-changing-works).
- Downloads go through your VPN, as torrents do.
- To open NZBGet itself, sign in as `starboard`, with the password `NZBGET_PASS` in `data/stack/.env` in the
  Starboard folder.

## If it does not work

- **The test says the server refused the sign-in:** check the user name and password on the provider's site.
- **Downloads are slow or stop:** lower **Connections** to the number your plan includes.

## Find out more

- [Install apps with Starboard](install-apps.md)
- [Change your install](change-your-install.md)
- [Basics, Full install and Everything: what each one has](install-types.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

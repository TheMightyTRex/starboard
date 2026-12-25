# Soulseek: Problems
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Find what is wrong with the Soulseek plug-in, then follow the numbered answer.

```flow
title: Find your answer
start: The Soulseek plug-in is not working as it should
q: What does its card say?
  Not signed in -> 1
  Starting -> 2
  Needs setting up -> 3
  Problem -> 4
  Signed in, but nothing downloads -> 5
1: Check the name and password #check-the-name-and-password
2: Wait for slskd to start #wait-for-slskd-to-start
3: Finish setting up #finish-setting-up
4: Check slskd and the VPN #check-slskd-and-the-vpn
5: Check Reelix #check-reelix
```

## Check the name and password

1. In **Settings**, **Find and download**, **Soulseek**, check that **Soulseek name** is the name you want. If the name already belongs to someone else, Soulseek refuses the password. Choose another name.
2. Enter the password again and save. It is never shown again, so enter it afresh.
3. Select **Apply settings now**. Wait a minute, then check the card.

## Wait for slskd to start

slskd takes about a minute to start, and longer after Starboard adds Soulseek's page to the VPN's ports, because the VPN apps restart once. If the card still says **Starting** after five minutes, read [Check slskd and the VPN](#check-slskd-and-the-vpn).

## Finish setting up

Open the plug-in's page, turn on **I understand how Soulseek works**, enter your Soulseek name and password, save, then **Turn on**.

## Check slskd and the VPN

1. In **Apps**, check the VPN (Gluetun) is running. Soulseek runs inside it and stops if it does.
2. In **System**, **Logs**, choose the plug-in's app container and read the last lines. Passwords are not written there.
3. If you changed what the VPN publishes, turn Soulseek off and on again so its page is added again.

## Check Reelix

1. Check that Reelix's download app for slskd passes its test: connection, API key and signed in.
2. The address is this server's address with port 5030. The API key is on Soulseek's **Use it in Reelix** line.
3. If Reelix cannot find finished files, check the remote path mapping: remote `/media/music/slskd`, local the folder where Reelix has `media/music/slskd`.

## Fewer results than you expect

The VPN does not forward a port for Soulseek, so people who also cannot accept connections cannot reach you, and the other way round. Fewer sources, longer queues. Forwarding a port at your VPN provider is something you do in the VPN's own settings, not here.

## Things this version does not do

- **Change Reelix for you:** it shows what to enter. Starboard never writes to Reelix from this plug-in.
- **Rest when idle:** it keeps running while it is added, about 100 MB.
- **Tried against a real Soulseek account:** not by the author. It was tested with a stand-in slskd and a real slskd that was not signed in. Reelix's side was not tried against a live slskd either.

## Find out more

- [Settings](../soulseek/settings.md)
- [Install](../soulseek/install.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

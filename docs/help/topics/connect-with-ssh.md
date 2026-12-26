[Help centre](../README.md) · Before you install · how-to
<!-- help: start / computer -->

# Connect to your server from another computer

SSH (secure shell) runs commands on your server from your own computer, as if you were sitting at it. You need it for
a server with no screen, such as a Raspberry Pi. At the end, your terminal is connected to the server and every
command you enter runs there.

## Before you begin

- The server is powered on and connected to your home network.
- SSH is on for it. On a Raspberry Pi you did this in [Prepare a Raspberry Pi](prepare-a-raspberry-pi.md).
- You know the server's name (hostname) or address, and the user name and password you chose.

## Steps

1. Open a terminal on your own computer. On Windows 10 or 11, open **Terminal** or **PowerShell** from the
   Start menu. On a Mac, open **Terminal** from Applications, Utilities. On Linux, read
   [Open a terminal](../basics/the-terminal.md#open-a-terminal).
2. Enter this command, with your user name and the server's name in place of `sam` and `starboard-pi`, then
   press Enter:

   ```bash
   ssh sam@starboard-pi.local
   ```

   ![The ssh command for sam at starboard-pi.local in a terminal on another computer (step 2) outlined](../images/connect-with-ssh-1-command.png)

3. The first time, SSH asks whether you trust this computer and shows a long code. Enter `yes` and press
   Enter.

   ![SSH asking whether to trust the computer, with the answer yes (step 3) outlined](../images/connect-with-ssh-2-trust.png)

4. Enter the server's password and press Enter. Nothing appears while you type: that is normal.

   ![SSH asking for the server's password (step 4) outlined, then the server's own prompt](../images/connect-with-ssh-3-password.png)

You are connected when the terminal shows the server's name before the cursor, such as
`sam@starboard-pi:~ $`.

To disconnect, enter `exit` and press Enter. To connect again, repeat steps 1, 2 and 4.

## If it does not work

- **"Could not resolve hostname":** your computer cannot find the server by name. Use its address instead,
  for example `ssh sam@192.168.1.20`. Your router's settings page lists each device and its address.
- **"Connection refused" or it waits and gives up:** the server is still starting, or SSH is not on.
  Wait a few minutes and try again.
- **"Permission denied":** the user name or password is wrong. Check them, including capital letters.

## Find out more

- [Addresses and ports](../basics/addresses-and-ports.md)
- [Start Starboard on Debian](start-on-debian.md) or [on Ubuntu Server](start-on-ubuntu-server.md)
- [Install Starboard on a Raspberry Pi](../guides/install-on-a-raspberry-pi.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

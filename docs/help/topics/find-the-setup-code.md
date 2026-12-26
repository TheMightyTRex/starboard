[Help centre](../README.md) · Install and update · how-to
<!-- help: start / install -->

# Find the set-up code

The set-up code is a one-time code that proves the person choosing Starboard's password is the person who installed
it. The installer shows it at the end. You can show it again on the server until you have chosen a password.

## Before you begin

- Starboard is installed and running. Read [Install Starboard with the installer](install-with-the-installer.md) or
  [Install Starboard from the ready-made image](install-from-the-ready-made-image.md).
- A terminal open on the server. Read [The terminal: entering commands](../basics/the-terminal.md).

## Steps if you used the installer

1. Find **Set-up code** in the **Open Starboard** box the installer showed at the end. Read
   [What it prints at the end](install-with-the-installer.md#what-it-prints-at-the-end).

   ![The installer's Open Starboard box, with Set-up code in it (step 1) outlined](../images/find-the-setup-code-1-box.png)

2. If you closed the terminal, open a new one and go to the Starboard folder:

   ```bash
   cd ~/starboard
   ```

3. Show the code. This prints the set-up code on its own:

   ```bash
   cat data/setup-token
   ```

   It is also in Starboard's log, on the line that starts "No password yet. Open the dashboard and enter this setup
   code:". To show the log:

   ```bash
   docker compose logs starboard
   ```

   ![cat data/setup-token printing the set-up code (step 3) outlined](../images/find-the-setup-code-2-file.png)

## Steps if you used the ready-made image

1. Open a terminal on the server.
2. Show Starboard's log:

   ```bash
   docker logs starboard
   ```

3. Find the line "No password yet. Open the dashboard and enter this set-up code:". The code is at the end of it.

   ![Starboard's log, with the line No password yet and the set-up code at its end (step 3) outlined](../images/find-the-setup-code-3-log.png)

## Things to note

- The code stays the same when Starboard restarts or updates, until you choose a password. After that it is
  deleted and no longer works.
- Copy the code exactly, with the same capital and small letters. It can include dashes and underscores.
- If you installed with `./install.sh --native`, show the log with `journalctl --user -u starboard` instead.

## If it does not work

- **"No such file or directory":** either you are not in the Starboard folder, or a password has already been chosen.
  In that case there is no code any more. Run `cd ~/starboard` and try again.
- **A password has already been chosen and you do not know it:** read
  [Reset a forgotten password](reset-a-forgotten-password.md). Resetting makes a new set-up code.
- **Starboard says "The set-up code is not right":** check you copied the whole code and nothing else, with no space
  at either end. Show it again with the steps here and copy it once more.

## Find out more

- [Create your password and sign in](create-your-password.md)
- [Reset a forgotten password](reset-a-forgotten-password.md)
- [Starboard does not open](starboard-does-not-open.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

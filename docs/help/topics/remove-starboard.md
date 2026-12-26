[Help centre](../README.md) · Install and update · how-to
<!-- help: use / updates -->

# Remove Starboard

Stop Starboard and take it off your server with one command. Your media apps are not affected. Keep the Starboard
folder, or move it somewhere safe, so you can bring your settings back if you change your mind.

## Before you begin

- A terminal open on the server. Read [The terminal: entering commands](../basics/the-terminal.md).
- If you might want your settings again, download a copy first. Read
  [Back up and restore Starboard's settings](back-up-settings.md).

## Steps if you used the installer

1. Go to the Starboard folder:

   ```bash
   cd ~/starboard
   ```

2. Stop Starboard and remove its container:

   ```bash
   docker compose down
   ```

   Starboard stops and no longer starts when the computer starts.

   ![docker compose down, with the container and network removed (step 2) outlined](../images/remove-starboard-1-down.png)

## Steps if you installed with --native

1. Stop Starboard and stop it starting with the computer:

   ```bash
   systemctl --user disable --now starboard
   ```

   ![The command that stops Starboard and stops it starting with the computer, with what it removed (step 1) outlined](../images/remove-starboard-2-native.png)

## Steps if you used the ready-made image

1. Go to the folder that holds `compose.image.yaml`:

   ```bash
   cd ~/starboard
   ```

2. Stop Starboard and remove its container:

   ```bash
   docker compose -f compose.image.yaml down
   ```

## If you turned on Disk health

The installer set up a small job that checks your disks every 30 minutes. It keeps running after Starboard is gone,
so remove it too.

1. Go to the Starboard folder:

   ```bash
   cd ~/starboard
   ```

2. Remove the job. It asks for your password:

   ```bash
   sudo deploy/install-smart.sh --remove
   ```

   It says "Removed the Disk health timer". The reports it already saved stay in the `smart` folder.

   ![deploy/install-smart.sh --remove, with Removed the Disk health timer (step 2) outlined](../images/remove-starboard-3-smart.png)

If you set up Disk pools, remove the pool helper too, with `sudo deploy/install-pool.sh --remove`. Your pool and the
files on its disks stay as they are.

## Your settings and the Starboard folder

The Starboard folder still holds your settings, API keys and backups, in the `data` and `backups` folders and the
`.env` file. None of the steps on this page removes them.

- **If you might use Starboard again:** keep the folder as it is. To start Starboard again later, run
  `docker compose up -d` in it, or `docker compose -f compose.image.yaml up -d` for the ready-made image.
- **If you want it out of the way:** move the whole folder somewhere else, such as an external disk or a folder for
  old things. It holds your API keys, so keep it somewhere private.
- **Only when you are sure** you will never want the settings again, delete the folder. This cannot be undone.

## Things to note

- Removing Starboard does not touch your media apps, your films and series, or anything Starboard installed for you
  with **Install apps**. Those keep running.
- Docker keeps a copy of Starboard's image, which takes some disk space. Removing it is optional. For the installer it
  is called `starboard:local`; for the ready-made image, `ghcr.io/themightytrex/starboard`. Remove it with
  `docker image rm` and the name.

## Find out more

- [Back up and restore Starboard's settings](back-up-settings.md)
- [Move Starboard to a new computer](../guides/move-starboard-to-a-new-computer.md)
- [Install Starboard with the installer](install-with-the-installer.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

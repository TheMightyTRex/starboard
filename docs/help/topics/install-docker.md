[Help centre](../README.md) · Before you install · how-to
<!-- help: start / computer -->

# Install Docker

Install Docker, the program that runs Starboard in its own sealed box, with a few commands in the terminal. At the
end, `docker compose version` prints a version number and you are ready to install Starboard.

[Set up everything with the Run first script](run-first.md) does all of this for you, and installs Starboard too.
Use this page to do it by hand.

## Before you begin

- A computer with Linux Mint 22.3, Debian 13, Ubuntu Server 26.04 or Raspberry Pi OS (64-bit), or a later version.
  Read [The four systems](what-you-need.md#the-four-systems).
- The password you use to sign in to that computer. The terminal asks for it.
- A terminal open on that computer. Read [The terminal: entering commands](../basics/the-terminal.md).
- Not sure what Docker is? Read [What Docker is](../basics/what-is-docker.md).

## Steps for Debian, Ubuntu Server and Raspberry Pi OS

1. Download and run Docker's own install script. It asks for your password and takes a few minutes:

   ```bash
   curl -fsSL https://get.docker.com | sh
   ```

   ![Docker's install script running in the terminal, with the command (step 1) outlined](../images/install-docker-1-script.png)

2. Let your user run Docker without `sudo` every time:

   ```bash
   sudo usermod -aG docker $USER
   ```

   ![The usermod command that lets the user sam run Docker (step 2) outlined, and docker in the list of groups after signing in again](../images/install-docker-2-group.png)

3. Sign out of the computer and sign back in. On a computer you reach over SSH (secure shell), close the
   connection and connect again. This makes step 2 take effect.
4. Open a terminal again and check that Docker works:

   ```bash
   docker compose version
   ```

   It prints a line such as "Docker Compose version" and a number. Docker is ready.

   ![docker compose version, with the version Docker Compose printed (step 4) outlined](../images/install-docker-3-check.png)

## Steps for Linux Mint

Docker's install script does not support Linux Mint, so install Docker from Mint's own software instead.

1. Install Docker and Docker Compose. It asks for your password:

   ```bash
   sudo apt install docker.io docker-compose-v2
   ```

   When it asks "Do you want to continue?", enter `y` and press Enter.

2. Let your user run Docker without `sudo` every time:

   ```bash
   sudo usermod -aG docker $USER
   ```

3. Sign out of the computer and sign back in.
4. Open a terminal again and check that Docker works:

   ```bash
   docker compose version
   ```

   It prints a line such as "Docker Compose version" and a number. Docker is ready.

## Things to note

- Adding your user to the `docker` group gives it full control of Docker, which is the same as administrator control
  of the computer. Only do this for your own user account.
- You only install Docker once. Updates to Docker come with the computer's normal software updates.

## If it does not work

- **"curl: command not found":** the computer does not have curl, the tool that downloads the script. Install it,
  then run step 1 again:

  ```bash
  sudo apt install curl
  ```

- **"permission denied" when you run a docker command:** you have not signed out and back in since step 2. Sign out,
  sign in, and try again. If it still happens, restart the computer.
- **"docker: 'compose' is not a docker command":** the Compose part of Docker is missing. On Linux Mint, run the
  install command in step 1 again. On the others, run Docker's install script again.
- **On Linux Mint, "Unable to locate package docker-compose-v2":** your copy of Mint is probably an older version.
  Update Mint to the newest version, then try again.

## Find out more

- [Install Starboard with the installer](install-with-the-installer.md)
- [Install Starboard from the ready-made image](install-from-the-ready-made-image.md)
- [Install Starboard on a Linux computer](../guides/install-on-a-linux-computer.md)
- [What Docker is](../basics/what-is-docker.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

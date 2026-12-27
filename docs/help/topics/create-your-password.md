[Help centre](../README.md) · Install and update · how-to
<!-- help: start / install -->

# Create your password and sign in

The first time you open Starboard, you enter the set-up code, name your dashboard and choose a password. Starboard then
signs you in and opens a short set-up guide: how to start, where your media goes, and your apps. Until the guide is
finished, Starboard shows only the set-up.

## Before you begin

- Starboard is installed and running. Read [Install Starboard with the installer](install-with-the-installer.md) or
  [Install Starboard from the ready-made image](install-from-the-ready-made-image.md).
- You have the set-up code. Read [Find the set-up code](find-the-setup-code.md).

## Steps

1. In a browser on the server, open `http://localhost:8095`. On another device at home, use the server's address
   instead, such as `http://192.168.1.20:8095`.

   Starboard opens the page **Create your password**.

2. In **Set-up code**, paste or enter the set-up code. When the Run first script opened the page, it is filled in.

   ![Create your password, with Set-up code (step 2) and Name your dashboard (step 3) outlined, with example data](../images/create-your-password-1-code.png)

3. In **Name your dashboard**, keep "Starboard" or enter a name of your own, such as "Sam's server". It appears in the
   header and the browser tab.
4. In **Choose a password**, enter a password of at least 10 characters. A short sentence works well, such as "the
   kettle is always on".
5. In **Enter it again**, enter the same password again.
6. Choose whether to turn on **Remember me on this device**. Leave it inactive on a shared computer. Read
   [Things to note](#things-to-note).
7. Select **Save password and continue**.

   Starboard signs you in and opens its set-up guide, **Set up Starboard**.

   ![Create your password, with Choose a password (step 4) and Save password and continue (step 7) outlined, with example data](../images/create-your-password-2-password.png)

8. Follow the guide. It asks one question per step, the same questions in the same order as the
   [set-up in the terminal](set-up-in-the-terminal.md#steps). Select **Continue** to save each step, or
   **Skip this step** to leave it. Read [Set up your dashboard after installing](../guides/set-up-your-dashboard.md).
9. On the last step, **Finish**, select **Go to Apps**. From then on, the dashboard is the first page after you sign
   in.

## Sign in after that

Next time, Starboard shows **Sign in to Starboard**.

1. In **Password**, enter your password.
2. Choose whether to turn on **Remember me on this device**.
3. Select **Sign in**.

   ![Sign in, with Password (step 1) and Sign in (step 3) outlined](../images/create-your-password-3-sign-in.png)

## Things to note

- Starboard has one password, shared by everyone in your home who uses it.
- You can leave the set-up guide early with **Keep the defaults and finish**. Everything it asks is also in
  **Settings**.
- Without **Remember me on this device**, Starboard signs you out when you close the browser, or after a day. With it,
  you stay signed in for 7 days, which you can change in **Settings**, **Security**.
- When a password is not right, Starboard selects what you entered, so you can enter the password again straight away.
  The red message goes as soon as you start to enter it.
- After five wrong passwords, Starboard waits 15 minutes before it lets that device try again.

## If it does not work

- **"The set-up code is not right":** copy the code again, exactly. Read [Find the set-up code](find-the-setup-code.md).
- **"Use at least 10 characters":** the password is too short. Add more characters.
- **"The two passwords are different. Enter it again.":** enter the password again in **Enter it again**.
- **"That password is not right. Check Caps Lock and try again.":** when signing in, check the Caps Lock key and enter
  it again. Focus goes to the field, and a screen reader reads the message. The wrong password is selected, so what you enter
  replaces it.
- **You have forgotten the password:** read [Reset a forgotten password](reset-a-forgotten-password.md).
- **The page does not open at all:** read [Starboard does not open](starboard-does-not-open.md).

## Find out more

- [Set up your dashboard after installing](../guides/set-up-your-dashboard.md)
- [Change your password](change-your-password.md)
- [Open Starboard from a phone or another computer](open-from-another-device.md)
- [Sign out everywhere](sign-out-everywhere.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

[Help centre](../README.md) · Before you install · how-to
<!-- help: start / computer -->

# Prepare a Raspberry Pi

Raspberry Pi Imager writes Raspberry Pi OS onto a microSD card. It sets it up so you can reach the Pi from your own
computer, with no screen or keyboard on the Pi. At the end, the Pi starts on your home network, ready for [Connect to
your server from another computer](connect-with-ssh.md).

## Before you begin

- A microSD card of 32 GB or more, and a computer with a card reader. Everything on the card is erased.
- The name and password of your Wi-Fi, unless the Pi will use a network cable.
- A Pi big enough for a media server. Read
  [Raspberry Pi and other small devices](what-you-need.md#raspberry-pi-and-other-small-devices).

## Steps

1. On your computer, download and install Raspberry Pi Imager from
   [Raspberry Pi's software page](https://www.raspberrypi.com/software/).
2. Put the microSD card in your computer and open Raspberry Pi Imager.
3. For the device, choose your Raspberry Pi model.
4. For the operating system, choose **Raspberry Pi OS (64-bit)**. On a Pi 3 or Zero 2 W you can choose **Raspberry Pi
   OS Lite (64-bit)** from **Raspberry Pi OS (other)**. It has no desktop, which leaves more memory for your apps.
5. For the storage, choose your microSD card. Check it is the card, not another disk.
6. When Imager asks whether to apply OS customisation settings, choose **Edit settings**.
7. Fill in the settings:
   - **Hostname:** a short name for the Pi, such as `starboard-pi`. You use it to find the Pi later.
   - **Username and password:** the account you sign in to the Pi with. Write the password down somewhere
     safe.
   - **Wireless LAN:** your Wi-Fi name and password, and your country. Leave it empty if you use a cable.
   - On the **Services** tab, turn on **Enable SSH** and choose **Use password authentication**.
8. Save the settings, choose **Yes** to apply them, and confirm that the card may be erased.
9. When Imager says it has finished, take the card out, put it in the Pi and connect the power.

   ![The Pi's first start, with starboard-pi login: and the user sam from the settings in Imager (step 9) outlined](../images/prepare-a-raspberry-pi-1-first-start.png)

   ![ping on the Pi, with 0% packet loss outlined: the Wi-Fi or cable works](../images/prepare-a-raspberry-pi-2-online.png)

   ![The Pi's model and aarch64, which shows the 64-bit system, outlined](../images/prepare-a-raspberry-pi-3-model.png)

The Pi takes a few minutes to start the first time. It is ready when its green light stops flashing.
Next, follow [Start Starboard on Raspberry Pi OS](start-on-raspberry-pi-os.md#steps).

## Things to note

- Imager's labels change between versions. If a label here is not on your copy, choose the same things in
  order: the device, the system, the card, then the customisation settings.
- A network cable is more reliable than Wi-Fi for a server, and faster for media.

## Find out more

- [Connect to your server from another computer](connect-with-ssh.md)
- [Start Starboard on Raspberry Pi OS](start-on-raspberry-pi-os.md)
- [Install Starboard on a Raspberry Pi](../guides/install-on-a-raspberry-pi.md)
- [What a home server is](../basics/what-is-a-home-server.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

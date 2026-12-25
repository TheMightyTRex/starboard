[Help centre](../README.md) · Everyday use · how-to
<!-- help: use / library -->

# Change where your VPN connects

Your VPN connects to a server in one place, such as a country or a city. The **VPN** card on the dashboard says
where. In **Settings**, **Downloads**, **VPN** you can choose another place, or let Starboard find the one that
answers quickest from your server.

## What the VPN card shows

- **Connected**, with the city and country, such as **Amsterdam, Netherlands**. Your downloads leave from there.
  If your VPN app does not say where it is, the card says **The VPN does not say where it is**.
- **Connecting**, while the VPN starts. Downloads wait until it is connected.
- **Not connected**, with a warning shape. Downloads may stop until it is back.
- **Not known**, when Starboard cannot read the VPN's state.

The card never shows your public internet address. It can be on a screen other people can read.

![The VPN card on the dashboard, with the place it is connected to (step 1) outlined](../images/change-where-your-vpn-connects-1-card.png)

## Choose another place

1. Go to **Settings**, then **Find and download**, then **VPN**.
2. Under **Location**, select **Choose a location**. Starboard asks the VPN app for its list of places. This takes a
   second or two, and happens only when you select the button.
3. Choose a place in the **Location** list. Each country is a group: **All of** the country lets the provider pick
   a server there, and a city picks that city.

   ![Settings, Find and download, VPN, Location, with the Location list (step 3) and Find best connection (step 1) outlined and the quickest places listed](../images/change-where-your-vpn-connects-2-location.png)

4. Enter **Your Starboard password**, then select **Change location**.
5. Read the warning, **Restart the VPN to change its location?**, then select **Restart and change location**.
   Select **Cancel** to keep things as they are.

   ![The warning Restart the VPN to change its location?, with Restart and change location (step 5) outlined](../images/change-where-your-vpn-connects-3-warning.png)

The VPN restarts, and so do the apps that download through it. Downloads stop for about a minute, then carry on.
A message under the button says each step: restarting, waiting to connect, then where it connected.

## Find the best connection

Select **Find best connection** under **Location**. Starboard asks one server in each country how quickly it
answers, then the cities of the three quickest countries. This takes up to 20 seconds.

The answer is the places that reply soonest from your server. It is **not** how fast downloads will be: that also
depends on how busy the server is. Some providers' servers do not answer these checks. When none answers,
Starboard says so and you choose from the list yourself.

Select **Choose this** beside a place to put it in the **Location** list, then change the location with the same steps.

## When there is no list

The list comes from the VPN app (Gluetun), which has its own list of servers for each provider. **Location** does not
show when Starboard cannot offer a list:

- your provider is not one Gluetun knows (a custom VPN set-up);
- Docker is not reachable from Starboard, or Gluetun is not running, so it cannot be asked.

Sometimes the list has no countries, regions or cities for your provider. Then **Choose a location** says **The
location cannot be changed here**, and gives the reason.

Starboard offers only places in the list. Gluetun cannot start the VPN in a place it does not know. With a custom
provider, change the location in your own VPN settings.

## Port forwarding

Some providers (Private Internet Access, Proton VPN, Perfect Privacy and PrivateVPN) forward a port so you can
share torrents. Not every server of those providers supports it, so the forwarded port can change when you change
place. The warning says so for those providers.

## Stop and start the VPN

To stop every download that goes through the VPN at once, go to **Settings**, then **Find and download**, then **VPN**. Under
**Start and stop**, select **Stop the VPN**. Starboard asks first, then asks for your password.

While the VPN is stopped, the apps that go through it, such as qBittorrent, have no internet. They never use your own
address instead. To carry on, select **Start the VPN**.

Gluetun may start the VPN again by itself when its health check is turned on. Starboard reads the state back and says
so.

## Find out more

- [Download without a VPN](download-without-a-vpn.md)
- [Pause, resume and remove downloads](manage-downloads.md)
- [Use and change the dashboard](use-the-dashboard.md)
- [Change your install](change-your-install.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

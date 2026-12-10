# Style eras, a Starboard plug-in
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

18 styles for Starboard, one for each major era of three design histories (desktop and phone systems from Apple, Google and Microsoft), from the first black and white desktops to recent glass, tonal and rounded designs. Each has a light and a dark set, checked for accessibility.

These are original designs **inspired by** the eras, named by year and traits. They use no logos, icons, trademarked names or fonts of any company: fonts come from your own device. They are not made, approved or endorsed by Apple, Google or Microsoft.

| Style | Era | Inspired by |
|---|---|---|
| Desktop classic (1984 style) | Classic desktop, 1984 to 1991 | The first black and white graphical desktop systems of the mid 1980s |
| Platinum (1997 style) | Platinum, 1997 to 2001 | The grey 3D design of late 1990s desktop systems |
| Gel and stripes (2001 style) | Aqua, 2001 to 2013 | The glossy pinstriped desktop design of the early 2000s |
| Brushed metal (2003 style) | Brushed metal, 2003 to 2007 | The silver brushed design of mid 2000s desktop systems |
| Leather and linen (2012 style) | Early skeuomorphic phone design, 2007 to 2012 | Phone interfaces of 2012 with linen, leather and glossy buttons |
| Flat and blur (2013 style) | Flat and blur, 2013 to 2019 | The 2013 redesign of phone interfaces: flat, white, frosted bars |
| Rounded sheets (2020 style) | Large rounded shapes, 2020 to 2024 | The 2020 desktop redesign with large corners, tinted sidebars and soft shadows |
| Holo (2011 style) | Holo, 2011 to 2014 | Phone interfaces of 2011: black, thin cyan lines, capital section labels |
| Paper and ink (2014 style) | Material 1, 2014 to 2018 | The 2014 design language of paper, ink and shadows |
| Clean cards (2018 style) | Material 2, 2018 to 2021 | The 2018 update with white cards, small corners and one accent |
| Tonal surfaces (2021 style) | Material 3, 2021 to 2024 | The 2021 system that builds every colour from one key colour |
| Expressive shapes (2025 style) | Material 3 Expressive, 2025 | The 2025 update with bigger shapes, bolder type and springs |
| Plain frames (1992 style) | Windows 3, 1990 to 1994 | Early 1990s desktop systems with white windows and heavy frames |
| Chiselled grey (1995 style) | Windows 95 and 98, 1995 to 2000 | The chiselled grey design of the mid 1990s |
| Blue and beige (2001 style) | Windows XP Luna, 2001 to 2007 | The blue and beige design of the early 2000s |
| Glass frames (2007 style) | Vista and Windows 7 Aero, 2007 to 2012 | The glass window frames of the late 2000s |
| Flat tiles (2012 style) | Windows 8 Metro, 2012 to 2015 | The flat, typographic design of 2012 |
| Acrylic (2017 style) | Windows 10 Fluent, 2015 to 2021 | The 2017 design system with acrylic and the reveal highlight |

Liquid glass (2025) and Mica (Windows 11) are in the Styles plug-in. Two eras had no dark set in their day, so each style's dark set is an extra in the same spirit.

## Install

Needs Starboard with plug-in API 1.14 or later.

1. In Starboard, go to **Settings**, then **Plug-ins**, then **Catalogue**, and find **Style eras**.
2. Select **Install**, read what it may do (add styles to Display, nothing else), enter your Starboard password and select **Install Style eras**.
3. Select **Display** in the header and choose a style.

## What it cannot do yet

Starboard's styles change colours, corners, fonts, shadows, gradients, texture and glass. They cannot yet change **motion** (how things move), button sizes, bevels or per-style animation, so each era's movement is not applied. The gallery's motion table lists what each era would use. Reduced motion in Display always wins. Details: the design note STYLES-DESIGN-LANGUAGES-2026-12-09.

## Gallery

Two tiers. The **full fidelity** pages (`python3 tools/make_style_eras_fidelity.py <folder>`) show each of 20 eras as closely as CSS allows, with its own motion, a controls sheet, a dialog and a Make it accessible switch; they are not limited by Starboard's styles API and show what it would need to carry. Sources are in `tools/style_eras_fidelity/` in the repository (a tool, not part of the plug-in, so it is not in the zip). The **API tier** shows the 18 manifest styles as Starboard draws them today.

`python3 tools/make_style_eras_gallery.py <starboard checkout> <folder>` builds a page with a live sample page for every style in light and dark, the era notes and the motion table. In Starboard, **Settings**, **Plug-ins**, **Style eras** shows the same styles with pictures.

Licence: MIT. Author: TheMightyTRexUK.

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

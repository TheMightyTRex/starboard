# Convert: Settings
<!-- Mirrored from the starboard-plugins repository by tools/sync-plugin-help.py: change it there. -->

Convert's settings are on its page in Settings: go to **Settings**, then **Watch and listen**, then **Convert**. Starboard draws them and keeps them.

## Converting

| Setting | What it does | Default |
|---|---|---|
| **Convert files** | Off, nothing is converted. On, it converts one file at a time in the hours you choose. | Off |
| **Convert to** | **HEVC (H.265)** plays on most devices. **AV1** makes smaller files that play on newer devices. Files already HEVC or AV1 are left as they are. | HEVC |
| **Processor cores** | 2, 3 or 4 cores. More cores convert faster but leave less for your other apps. It always runs at the lowest priority. | 2 cores |

## What it converts

| Setting | What it does | Default |
|---|---|---|
| **Films** | Files in `media/movies`. | On |
| **Series** | Files in `media/tv`. | On |
| **4K files** | Off, files larger than 1080p are skipped. On, 4K files are converted too. Each takes about four times as long as a 1080p file and uses up to 2 GB of memory. | Off |

## When

| Setting | What it does | Default |
|---|---|---|
| **Start from** | The time it may start a new file. | 01:00 |
| **Start nothing after** | After this time no new file starts. A file it started is finished, so it can run on past this time. The hours may run past midnight, such as 22:00 to 06:00. | 06:00 |

## Checks

| Setting | What it does | Default |
|---|---|---|
| **Keep only when it saves at least** | A new copy that is not this much smaller is not kept. It cannot be set lower than 20%. | 20% |
| **Keep only with a VMAF score of at least** | VMAF compares the picture of the new copy with the original, out of 100. 93 seems the same as the original to most people. From 80 to 99. | 93 |

## Holding folder

**Holding folder** lists the originals of converted files, with when, the saving and the VMAF score. **Put back** returns the original to where it was and moves the converted copy to `media/.holding/convert/.replaced`. Nothing is deleted.

**Last files tried** lists the last 100 files tried, newest first, with what happened and why: **Converted**, **Kept as it was**, **Skipped** or **Failed**.

## Stop converting

**Stop converting**, on its page, stops the file being converted. The original is unchanged, and nothing more starts until the next hours.

## Find out more

- [Install](../convert/install.md)
- [Problems](../convert/problems.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

[Help centre](../README.md) · Everyday use · how-to
<!-- help: use / library -->

# Search for and add films, series, music and books

Search checks your library first, so you know straight away whether you already have something. After that,
under **Not in your library**, it lists what Reelix can find, and you add it with one button. Radio shows and
podcasts have **Follow** instead.

## Before you begin

- Reelix is in Starboard with its key. Install apps adds it for you. Read [Install apps](install-apps.md).
- Without Reelix, Search uses Sonarr, Radarr, Lidarr and Readarr instead. Read
  [Without Reelix](#without-reelix).

## Steps

![The Search page with example data, with Discover (step 1) and Your library (step 2) outlined](../images/search-and-add-1-start.png)

1. Enter a name in the search box at the top of the side menu. It opens the **Search** page. On a phone, open the
   menu button in the header first. The search box is at the top of the menu.
2. Before you type, Search shows your library: **Recently added**, then each kind with how many you have, such as
   **Films** and **64 films**. Select a kind to open it in the Library.

![The Search page with example data after entering harbour, with steps 3, 4 and 5 outlined](../images/search-and-add-2-results.png)

3. Enter at least two letters of the name, such as `harbour`. Results appear as you enter it.
4. **In your library** lists what you already have, by kind, with whether each one is in your library, wanted or
   not released yet. Select a title to open its page, or the **All** link, with the count, to list every match in the Library.
5. **Not in your library** lists what Reelix finds that you do not have, in a group for each type, such as
   **Music artists (2)**. Each group says where it goes, such as **Adds to Music**, and the best match comes first.
   Every result has its type, such as **Film** or **Music artist**.

   Select **Add** beside the one you want. For a radio show or podcast, select **Follow**. Read
   [Follow radio shows and podcasts](follow-radio-shows.md).

![The Add panel with example data, with Quality (step 6), Folder (step 7) and Add the film to Films (step 9) outlined](../images/search-and-add-3-add.png)

6. The panel names the type, such as **Add the artist Robert Miles**. **Goes to** says where it goes, and **Reelix
   wants** says what Reelix then searches for.

   A film can share its name with an artist. When a result of another kind has the same name, a notice says so.
   Select **Add the artist instead** if you meant the other one.

   Choose the **Quality**: how good a copy Reelix searches for.
7. Choose the **Folder** it goes in. Each folder shows the free space on its disk. For a book, in **Get it as**,
   choose **Ebook**, **Audiobook** or both.
8. Leave **Start searching for it now** ticked, so Reelix searches for it straight away. Untick it to add it now
   and search later.
9. Select the button that names the type and the place, such as **Add the artist to Music**. The button beside the
   result changes to **Added to Music**. A message says what Starboard added and where, with **Open Music**. It
   shows there at once, marked **Waiting for Reelix**, then as **Wanted** until a file arrives.

### Filter the rows on a Discover page

Use this to narrow every row on a Discover page at once, such as to films you do not have, from one decade.

1. Go to **Find more**, then **Discover**, then the **Films**, **TV**, **Music**, **Radio**, **Books** or **Audiobooks** tab. A bar of
   filters appears once the first row has loaded.
2. Choose **In your library** or **Not in your library**, then choose a **Year** (a decade), **Released** or **Not
   released**, or a **Language**. A filter shows only when the rows have something to tell apart, and each choice says
   how many covers it leaves.

   ![A Discover page with example data, with the filter bar (step 1) and Year (step 2) outlined](../images/search-and-add-4-discover-filters.png)

3. Starboard hides the covers that do not match, in every row, and says how many are shown, such as **9 of 12 shown**.
   A row with nothing left says so. Select **Clear filters** to show everything again.

The filters combine, and Starboard remembers them for your account on every Discover page. They apply to the rows
loaded so far, so a row further down is filtered as it appears.

## Things to note

- Each search has its own address, such as `http://192.168.1.20:8095/search.html?q=harbour`, so you can bookmark
  or share a search.
- **Not in your library** asks Reelix, which asks sites such as TMDB (The Movie Database) and Open Library. It
  can take a few seconds. Each type appears as soon as it is ready, and the groups are put in best match order once
  every type has answered.
- Reelix needs a TMDB key to find films and series. Books, music and radio need no key.
- To get what you follow but do not have yet, use **Downloads**, then **Wanted**. Read
  [Find and get what is missing](get-what-is-missing.md).
- Covers come through Starboard, so your browser never contacts the image sites.
- Starboard has six types: Films, TV, Music, Radio, Books and Audiobooks. A page that cannot offer all six says why.
  Search finds audiobooks with Books. Follow radio shows from **Find more**, then **Discover**, then **Radio**.
- **Requests** takes films and series only.
- A plug-in may add a type of its own, such as comics, with its own words and icon. It cannot change Starboard's six.

## Search the sites directly

**Search the sites**, next to **Search**, asks every site Reelix searches for one release, so you can compare size,
seeders and age. Choose **All**, **Films**, **TV**, **Books**, **Audiobooks** or **Music**.

![Search the sites with example data, with the kind choice at Audiobooks outlined](../images/search-and-add-5-sites.png)

- **Books** lists ebooks and audiobooks together. **Audiobooks** lists audiobooks only.
- The choice is in the address as `kind=audiobooks`, so you can bookmark it.
- There is no choice for radio, because Reelix cannot search the sites for radio.
- To find a radio show, select **Find more**, then **Discover**, then **Radio**. Read [Follow radio shows and podcasts](follow-radio-shows.md).
- An older Reelix may ignore the audiobook filter and list ebooks as well.
- Some sites answer with their newest items, whatever words you enter. Starboard hides what does not match.
- **Audiobooks** keeps a release from a spoken-word category, or one named audiobook, M4B, unabridged, read by or narrated.
- **Audiobooks** and **Books** keep a release only when its name has every word you searched for. Small words such as "the" do not count.
- Films, TV and Music hide a release only when its name has none of your words.
- The page says how many results it hid and why. Select **Show them** to list them, and **Hide them again** to put them away.
- **Best match first** puts releases with every word first, then the ones with most seeders.

## A Discover page from a plug-in

A plug-in can add a page to Discover of its own. The first is AudioBookBay (cached), in the plug-ins collection. Once the plug-in is turned on, its name appears under **Plug-in pages** in the side menu.

1. Go to **Find more**, then **Plug-in pages**, then the plug-in's name.
2. Choose a view, such as **Newest**, **Categories**, **Authors** or **Series**. A list of categories, authors or series opens into its books when you choose one.
3. To search, type at least 2 letters in the search box and select **Search**.
4. Select **Add** on a book. Starboard sends it to Reelix as an audiobook and says where it went. If Reelix has no torrent site turned on, it tells you.

The covers and the list come from the plug-in, which keeps its own copy on your server. Starboard does not ask the plug-in anything until you open its page.

## Without Reelix

When Starboard has no Reelix with a key, Search uses every Sonarr, Radarr, Lidarr and Readarr you have added. Enter
the name and select **Search**. Select **Add** beside a result and check the **Quality profile**, **Folder** and
**Start searching for it now**. Then select **Add to** and the app's name, such as **Add to Radarr**.

A result you already have says **In library**. Read [Add an app](add-an-app.md).

## If it does not work

- **Nothing in your library matches:** check the spelling, or try fewer words. The Library may still be reading
  from Reelix: wait a minute and type again.
- **Reelix found nothing else:** check the spelling, or try fewer words.
- **Reelix cannot find films until it has a TMDB key:** add a TMDB key to Reelix in **Settings**, then
  **Apps**, then **Reelix**. Read [Change Reelix's settings in Starboard](change-reelix-settings.md).
- **Reelix has no folder for this kind yet:** Reelix needs a folder for films, series, books or music before it
  can add one. Add one in **Settings**, then **Apps and plug-ins**, then **Reelix**. Read
  [Change Reelix's settings in Starboard](change-reelix-settings.md).
- **Some results may be missing** (without Reelix): one of your apps did not answer. Select **View apps** to
  find out which one. Read [An app shows as not responding](app-not-responding.md).

## Find out more

- [Browse your library](browse-your-library.md)
- [Follow radio shows and podcasts](follow-radio-shows.md)
- [Pause, resume and remove downloads](manage-downloads.md)
- [Find out what is coming up](coming-up.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

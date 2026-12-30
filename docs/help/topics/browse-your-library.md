[Help centre](../README.md) · Everyday use · how-to
<!-- help: use / library -->

# Browse your library

The Library shows everything Reelix holds: TV, films, music, radio, books and audiobooks. Each kind has a wall of
covers with an A to Z list. Each film, series, artist, show or book has its own page with its episodes, albums or
reading order.

## Before you begin

- Reelix is in Starboard with its key. Install apps adds it for you. Read [Install apps](install-apps.md).
- To mark titles as watched, Jellyfin is in Starboard with its key.

## Steps

![The Films wall with example data, with Library in the side menu (step 1), Search your films (step 3) and the filters (step 4) outlined](../images/browse-your-library-1-wall.png)

1. Select **Your media** in the side menu. On a phone, open the menu button in the header first.
2. Choose a kind in the menu along the top: **TV**, **Films**, **Music**, **Radio**, **Books** or **Audiobooks**.
   **My library** shows them all as covers, A to Z.
3. Optional: to find one title, type part of its name in **Search your films** (or series, books and so on).
   The wall shows only what matches as you enter it.
4. Optional: to show only some, select a filter, such as **Wanted** or **Not released**. Each filter says how many it
   holds. Select it again to show everything.
![The Films wall with example data at the letter M, with steps 5 and 6 outlined](../images/browse-your-library-2-letters.png)

5. Optional: to jump to a letter, select it in the row of letters, such as **M**. Letters with
   nothing under them are greyed out and cannot be selected.
6. Optional: to change the order, choose **A to Z**, **Recently added** or **Year** in the sort list. Choose
   **Covers** or **List**, and **Small covers**, **Medium covers** or **Large covers**.
![A series page with example data, with its name (step 7) and TV, the way back to the wall (step 8) outlined](../images/browse-your-library-3-item.png)

7. Select a title to open its page. It shows the name, what it is, how much of it you have, and:
   - **Episodes** for a series or radio show, with each one's number, date and whether you have it. A series
     with more than one season shows each season on its own, with how many of its episodes you have. The newest
     season is open; select another season's name to open it.
   - **Reading order** for a book in a series.
   - **Albums** for an artist.
   - **Collection** for a film in a collection.
   - **About**, with the details Reelix knows.
8. To go back, select the back link with the kind's name, such as **Films**.

### Get, follow or delete a title

A title's page has buttons for what Reelix can do with it. Each one shows only when it applies.

- **Find it**, **Find wanted episodes** (series, with a number, and radio shows) or **Find wanted albums** (artists):
  Reelix searches for it now. A season you do not have all of has **Find** a number **wanted episodes**. An artist's
  button searches for up to 100 albums at a time.
- **Choose a download**, for a film you do not have or a season: Reelix lists what its sites have, best first.
  Select **Use this one**. A copy Reelix turned down says why, and has **Use it anyway**.
- **Follow** or **Stop following**: whether Reelix keeps searching for new episodes, releases or books.
- **Watched** or **Not watched**: from Jellyfin. Select it to change it, for a title, a season or an episode.
  It shows only when Jellyfin has the title.
- **Delete**: Reelix stops following the title and takes it out of your library. Tick **Delete its files too**
  to remove the files as well.


To change several titles at once, select **Select several** at the top of any tab. A tick appears on each cover. Tick
some, then select **Follow** or **Stop following**.

Films, series, artists, books and audiobooks also have **Delete**; a radio show cannot be deleted here. Starboard
changes up to 100 at a time. Select **Done** when you have finished.

### Add the books a series is missing

Use this when a series on **Books** or **Audiobooks** has gaps. It replaces **Add the rest** on a series page.

1. Go to **Your media**, then **Books** or **Audiobooks**, then **Series**.
2. To check every series, select **Add missing books in every series**. For one series, open it and select **Add missing books in this series**.
3. A question lists the books, grouped by series, with every book ticked. Untick any book you do not want. The list also says:
   - Where each book came from: **from Reelix**, or **from Audible** for a book Reelix does not know yet.
   - **Not out yet** and the date, for a book that is not released.
   - How many books it left out: box sets, books with no place in the series and other editions of a book you hold. It also leaves out books by an author Reelix does not follow.
   ![The question Add books to Wanted with example books grouped by series, each ticked, the count of books chosen (step 3) and Add to Wanted (step 4) outlined](../images/browse-your-library-6-missing.png)

4. Select **Add to Wanted**. The page says how many are done and carries on if you leave it. The books join **Wanted** for the format of the tab you are on: ebooks from **Books**, audiobooks from **Audiobooks**.

Reelix searches for the books that are out, 10 at a time with a minute between groups, up to 100 in one run. It does not wait for Download hours. Books not out yet are followed, and Reelix searches when a release appears. Search from **Wanted** for any the run did not reach.

A series counts for a format only when you already have or follow a book of it in that format. An ebook series does not add audiobooks. Books from Audible need your Audiobookshelf series. If your Reelix is too old to say which books are missing, the page says to update Reelix and changes nothing.

## Keep your favourite view

When you change the order, the layout, the cover size or a filter, **Save this view as default** appears. Select
it, and that kind always opens that way, on any device you sign in from. To go back to A to Z with medium covers,
go to **Settings**, then **Watch and listen**, then **Lists**, and select **Reset Library views**.

![Settings, Watch and listen, Lists with example data, with Reset Library views outlined](../images/browse-your-library-4-reset.png)


## Things to note

- To add something new, use **Search**: it searches your library first, then finds what you do not have yet.
  Read [Search for and add films, series, music and books](search-and-add.md).
- **Networks**, **Collections**, **Stations**, **Series** and **Authors** group the same titles another way.
  Select a group to show its titles on the wall.
- **A publisher's folder of series is one card.** When Audiobookshelf keeps many series in one folder, the **Series** page shows one **Group** card for it, with the counts. Select the card to show its series. To go back, select **Series** in the path at the top; a search also lists series inside a group.

![Library, Audiobooks, Series with example data, with the Group card for a publisher's folder of 20 series outlined](../images/browse-your-library-5-group.png)

- **Each book has one real series.** Open Library files a book under every series it ever had, such as an imprint or an edition. Starboard keeps one real series for each book, for example Discworld. A book with no real series shows under its author only, and a series named in Audiobookshelf is used.
- To change how groups work, go to **Settings**, then **Watch and listen**, then **Audiobooks**, and find **Series groups**.
  You can turn grouping off, choose how many series make a group (8 by default), give a group another name and add
  series by name. A series Reelix adds later joins its group when its publisher names the group.
- Something added in the last few minutes may take a moment to appear. Starboard reads the list again from
  Reelix when it is more than five minutes old.
- Covers come through Starboard, so your browser never contacts the image sites. To show plain tiles instead,
  go to **Settings**, then **Keep it healthy**, then **Performance**. Turn on **More settings**, then turn off **Posters on Coming up
  and the Library**.
- With the keyboard, Tab reaches the letter row once. Use the arrow keys to move along the letters, and Enter to
  jump. The page moves to that letter's heading.

## If it does not work

- **Add Reelix with its key first:** Starboard has no Reelix with a key. Install Reelix with
  [Install apps](install-apps.md), or add it in **Settings**, then **Apps and plug-ins**, then **Your apps**, with its key.
  Read [Find an app's API key](find-an-api-key.md).
- **Showing what Starboard read last time:** Reelix did not answer the last time Starboard asked. The page shows
  the list from before, and Starboard tries again in a few minutes. Check that Reelix is running on the **Apps**
  page.
- **There are no films in Reelix yet** (or series, books and so on): Reelix holds none of that kind. Find some with
  **Search** and add them.
- **A cover shows only the title:** the image site did not send a picture, or covers are inactive.
- **Reelix could not search** in **Choose a download**: read the message under it. Check that Reelix has sites
  to search. Read [Choose Reelix's indexers (sites to search)](choose-sites-to-search.md).

## Find out more

- [Search for and add films, series, music and books](search-and-add.md)
- [Follow radio shows and podcasts](follow-radio-shows.md)
- [Find out what is coming up](coming-up.md)
- [Find and get what is missing](get-what-is-missing.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

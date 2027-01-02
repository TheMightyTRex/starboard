[Help centre](../README.md) · Developers
<!-- help: dev / plugins -->

# Add a setup wizard to your plug-in

A setup wizard asks a person only what your plug-in needs, and fills in the rest. Starboard draws it, tests each step
and saves each answer. You write a few lines in the manifest.

It needs plug-in API 1.42 (`"starboard_api": ">=1.42 <2.0"`). It takes about 20 minutes, with a plug-in you have already made.

Read [Make your first plug-in](make-a-plugin.md) first if you have not made one. Every field is in
[A setup wizard (setup_wizard)](plugin-manifest-reference.md#a-setup-wizard-setup_wizard). How it runs is in
[A setup wizard (API 1.42)](plugin-api-reference.md#a-setup-wizard-api-142).

## Step 1: ask one question in each step

Each step asks one thing. Give it an `id`, a `title`, a `question` and a `kind`. Then say where the answer goes with `saves`.

```json
"setup_wizard": {
  "title": "Set up Radio speakers",
  "finish": "Finish set-up",
  "steps": [
    {"id": "tell", "title": "This plug-in's address", "question": "Where can Radio reach these speakers?",
     "kind": "address", "detect": "own_address", "saves": {"setting": "own_address"}}
  ]
}
```

Use `"saves": {"setting": "..."}` for one of your own settings. Starboard checks the value as your Settings page does.
A step can be `optional`, and the person can always choose **Skip set-up for now**.

## Step 2: let Starboard fill in what it can

Add `detect` and the answer arrives already filled in, marked **Detected**. You can detect:

- `own_address`: this server's home address and your plug-in's port.
- `plugin_address:<id>`: the address of another plug-in, such as `plugin_address:radio`.
- `media_folders:<folder>`: the folders inside a media folder you mount, as options for a `multi` step.
- `jellyfin_address` and `time_zone`.

Starboard reads these from what it already knows. It sends nothing to your plug-in, so a resting plug-in stays resting.

## Step 3: test each answer

Add `"check": "reach"` to an address step. Starboard asks the address for `/health` once. Use `"check": "folder"` for a folder.
For anything else, name your own test in `checks` with a `path`, and Starboard posts the answer to it.

A failed check says why in plain words. The person can fix the answer or choose **Continue anyway**.

## Step 4: share results with other plug-ins

Publish a result in `share`, and say who may read and who may write. A result tied to one of your settings is that setting.
A second plug-in names it in `uses`, for example `"uses": ["radio.lan_stations:write"]`.

The install panel lists each use before anyone installs. Secrets are never shared. Read
[Shared results](plugin-api-reference.md#a-setup-wizard-api-142) for the rules.

## Step 5: set up the plug-in you need first

Suppose your plug-in lists Radio in `needs_plugins`, and Radio was never set up. Mark Radio's steps with `essential_for`
and list your plug-in's id. The wizard then asks those steps first, with Radio's name beside them. Starboard saves each
answer as Radio's own setting, so the person answers nothing twice.

Keep `essential_for` to the few things your plug-in cannot work without.

## Step 6: do the last part only you can

Name an `apply` path, such as `/setup/apply`. After **Check your answers**, Starboard posts `{"action": "apply", "answers": {...}}`.
Your plug-in makes its folders and config, and answers `{"said": "...", "checks": [{"name", "ok", "message"}]}`.

Make `apply` safe to run twice. The person may run the wizard again.

## Step 7: test it

1. Run `python3 -m unittest` for your plug-in, with a test for `apply` that runs it twice.
2. Check the manifest with the Starboard checker, as in [Test and publish a plug-in](test-and-publish-a-plugin.md).
3. Add the plug-in, open its page and choose **Set up**. Go through every step with the keyboard alone.
4. Choose **Run setup again** and check that nothing is lost.

The wizard is the shared one, so headings, focus, errors and status lines are already accessible. Add nothing of your own to it.

## Find out more

- [Make your first plug-in](make-a-plugin.md)
- [Plug-in manifest reference](plugin-manifest-reference.md)
- [Plug-in API reference](plugin-api-reference.md)
- [Write a plug-in that updates safely](update-a-plugin-safely.md)
- [AI prompts for developers](ai-prompts-for-developers.md)

<!-- footer: download rights -->

---

**Download only what you have the right to.** Use the download apps only for files you have the right to download.
Examples are open-source software, works in the public domain and your own backups. Downloading films, series, music or
books without the copyright holder's permission is against the law in the UK and most other countries. Starboard
does not host or provide any files, and you are responsible for what you download.

**Need help?** Ask on the [Starboard Discord support server](https://discord.gg/xN9bf2H4vv).

<!-- /footer -->

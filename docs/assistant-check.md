# File Search verification with 200 articles

## How do I add a YouTube video?

### Playground result

The [Playground screenshot](playground-youtube-200.png) shows the sample question, **Searched files**, four instructions and the article title. The steps match [How to Use YouTube with OptiSigns](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns). They cover selecting the YouTube app, pasting a supported link, setting playback options, saving and assigning the asset.

Both filenames shown in Playground match the [indexed snapshot](live-sync.log). Each Markdown file contains the same title and source URL.

| File shown in Playground | Supporting content |
| --- | --- |
| `npt-360051014713-ab8b92b9b15b7b45-2.md` | Video links, captions, mute, start and end times, Save |
| `npt-360051014713-ab8b92b9b15b7b45-3.md` | Screen assignment, playlists and schedules |

Playground displays a linked title. The screenshot does not show a literal `Article URL:` line or the link destination. The source URL above comes from the two cited files.

[Earlier Playground checks with 50 articles](assistant-check-50.md)

### Separate Responses API result

The API returned five steps and cited chunks 1 and 2 of the same guide. It printed the correct URL with the shorter label `Article:`.

```text
To add a single YouTube video:

1. In the OptiSigns portal, go to **Files/Assets** → **Apps**.
2. Search for **YouTube** and select the app.
3. Paste the video’s link into **URL**. Public or unlisted video and Shorts links are supported.
4. Optionally adjust captions, mute, or playback start/end times, then click **Save**.
5. Assign the saved asset to your screen, or add it to a Playlist.  

Article: https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns
```

### Reproduce the API check

Run `python main.py --ask` with access to the same [indexed snapshot](live-sync.log). A fresh scrape can change the selection because Zendesk ranks articles by their last update. The guide ranked 164th on this run. The scraper uses the same selection rule for every article.

| Setting | Recorded value |
| --- | --- |
| Request time | 2026-12-18T01:15:10+00:00 |
| Model and instructions | `gpt-6-luna` with the [verbatim prompt](../src/config.py#L12-L16) |
| Knowledge base | `kb-npt-sync-v1`, 200 articles, 483 indexed Markdown chunks |
| Tools | One File Search call, three results, Web search disabled |
| Usage | 4,095 input tokens and 209 output tokens |
| Estimated query cost | USD 0.003014 at [standard rates](https://developers.openai.com/api/docs/pricing/) including one File Search call |

All three retrieved passages matched the saved Markdown after whitespace normalization. The response cited the first two chunks of the single-video guide. Both file IDs matched the indexed files.

| Retrieved file | Cited |
| --- | --- |
| `npt-360059386254-d17b60668da085b7-1.md` | No |
| `npt-360051014713-ab8b92b9b15b7b45-1.md` | Yes |
| `npt-360051014713-ab8b92b9b15b7b45-2.md` | Yes |

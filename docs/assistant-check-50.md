# Earlier File Search checks with 50 articles

## Playground screenshots · December 18, 2026

Both screenshots show **Searched files**. All five displayed chunk filenames match the article IDs, content hashes and part numbers regenerated from the [50-article snapshot](live-sync-50.log). The answer text uses `Article:` for the URL in both cases. The assignment prompt specifies `Article URL:`.

### [How do I add a YouTube video?](playground-youtube.png)

**Partial.** Playground identifies the YouTube app and acknowledges that the exact setup instructions are missing. The linked [AI Connector article](https://support.optisigns.com/hc/en-us/articles/56987330525587-Connect-ChatGPT-Claude-and-Grok-to-OptiSigns-Digital-Signage-with-AI-Connector) lists YouTube as an available app. The other two cited files discuss [internet connectivity](https://support.optisigns.com/hc/en-us/articles/360016376793-What-happen-if-internet-connection-is-lost) and [Roku limitations](https://support.optisigns.com/hc/en-us/articles/360042143333-Roku-Release-Notes-Limitation). None of the three explains where to paste the video link or how to save the asset. The [dedicated YouTube guide](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns) was outside the sample.

### [How do I restore a deleted playlist in OptiSigns?](playground-playlist.png)

**Verified.** The [Trash guide](https://support.optisigns.com/hc/en-us/articles/58353855836307-How-to-Use-Trash-to-Restore-Deleted-Content) explains how to select a playlist and restore it to its original folder if that folder still exists. The [playlist FAQ](https://support.optisigns.com/hc/en-us/articles/28295104605843-How-to-Create-Use-Playlists) confirms the 30-day recovery window.

## Separate Responses API checks

On December 18, 2026, the Responses API used `gpt-6-luna`, the [assignment prompt](../src/config.py#L12-L16) and the [verified store](live-sync-50.log) of 50 articles. Each independent request used one File Search call with up to three results. Web search was disabled. All six retrieved passages matched the saved Markdown after whitespace normalization. The following blocks preserve the API answers. The YouTube result differed from the Playground response.

### How do I add a YouTube video?

**Failed.** The [Streaming App guide](https://support.optisigns.com/hc/en-us/articles/16364134190355-How-to-use-Streaming-App-with-OptiSigns) explains how to enter a stream URL. It never mentions YouTube. The [official guide for a single YouTube video](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns) specifies the YouTube app. That guide was used only for comparison. It was absent from the 50 articles selected in Zendesk update order. Six articles mention YouTube, but none gives the setup steps.

The check at 00:51:12 UTC used 4,033 input and 207 output tokens.

```text
To add a YouTube video in OptiSigns, create a **Streaming App** asset:

1. In the OptiSigns portal, go to **Files/Assets** → **Apps** and choose **Streaming App**.
2. Enter a name and paste the video’s streaming URL in the **URL** field.
3. Click **Save**, then preview the asset. You can assign it to a screen or add it to a playlist or schedule. 

Article: https://support.optisigns.com/hc/en-us/articles/16364134190355-How-to-use-Streaming-App-with-OptiSigns
```

File citations returned in the response metadata include `npt-16364134190355-8699ab85cd9ff4e6-1.md`.

### How do I restore a deleted playlist in OptiSigns?

**Passed the source check.** The [Trash guide](https://support.optisigns.com/hc/en-us/articles/58353855836307-How-to-Use-Trash-to-Restore-Deleted-Content) confirms the Playlists sidebar, Restore action, 30-day retention period and role restrictions. If the original folder has been deleted, the restored item goes to the root. This example tests retrieval for a covered topic.

The check at 00:51:16 UTC used 4,055 input and 197 output tokens.

```text
1. Open **Playlists** and click **Trash** in the sidebar.
2. Select the deleted playlist, then click **Restore** (or use its **⋮** menu). It returns to its original location.
3. Playlists stay in Trash for **30 days**. If you don’t see it, check whether you have permission to view items deleted by someone else; Owners and Super Admins can see all items, while other roles see only their own. 

Article: https://support.optisigns.com/hc/en-us/articles/58353855836307-How-to-Use-Trash-to-Restore-Deleted-Content
```

File citations returned in the response metadata include `npt-58353855836307-5a4edd0adb29ada2-2.md`, `npt-28295104605843-51062dc616865cb0-5.md`.

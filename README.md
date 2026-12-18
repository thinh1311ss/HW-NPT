# OptiBot Mini-Clone

Python saves the 200 most recently updated public English articles from the OptiSigns Help Center as `data/articles/<article_id>.md` using the Zendesk API.

## Run locally

Use Python 3.11+ in a virtual environment. Set `OPENAI_API_KEY` in `.env` before the sync.

```sh
python -m pip install -r requirements.txt
cp -n .env.sample .env
python -m unittest discover -s tests -v
python main.py --dry-run
python main.py --from-local
python main.py --ask
```

`--dry-run` fetches and splits articles. `--from-local` uploads the saved snapshot. Run `python main.py` to do both in one step.

## Playground test

**How do I add a YouTube video?**

The [YouTube guide](https://support.optisigns.com/hc/en-us/articles/360051014713-How-to-Use-YouTube-with-OptiSigns) ranked [164th by last update](docs/live-sync.log#L9) on December 18, 2026. We repeated the same question after expanding the store from 50 to 200 articles.

| First run · 50 articles · 145 chunks | Second run · 200 articles · 483 chunks |
| --- | --- |
| [![Playground citing the AI Connector article](docs/playground-youtube.png)](docs/playground-youtube.png) | [![Playground citing the YouTube guide](docs/playground-youtube-200.png)](docs/playground-youtube-200.png) |
| **Partial.** OptiBot named the YouTube app but [cited AI Connector](docs/assistant-check-50.md) and omitted how to enter the URL and save. | **Correct.** OptiBot gave four steps from selecting the app to showing the video on screen and [cited two passages from the guide](docs/assistant-check.md). |

Click either image to enlarge it. In [Playground](https://platform.openai.com/chat/), select `gpt-6-luna`, paste the [system prompt](src/config.py#L12-L16) verbatim and attach `kb-npt-sync-v1` via **File search**. Leave Web search off.

## Chunking and updates

Each chunk includes its title and URL. A 450-word limit keeps related fields together. Up to 60 words of paragraph overlap preserve context. OpenAI indexes each file with a 4,096-token ceiling and no extra overlap.

The sync compares article IDs, hashes and part numbers. It [added 150 articles](docs/live-sync.log), retained the [original 50](docs/live-sync-50.log) and uploaded zero files on repeat.

## Daily job

Run `docker build -t kb-sync .` then `docker run --rm --env-file .env kb-sync`. [Daily sync](.github/workflows/daily.yml) uses repository secret `API_KEY` and optional variable `VECTOR_STORE_ID` at 02:17 UTC. [Docker tests](docs/local-run.log) passed. Hosted job logs await deployment.

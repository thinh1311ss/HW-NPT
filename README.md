# OptiBot Mini-Clone

OptiBot searches the 200 most recently updated English articles in the OptiSigns Help Center.

## Setup

Use Python 3.11+ on macOS or Linux. Run these commands, then set `OPENAI_API_KEY` in `.env`.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.sample .env
```

## Run locally

```sh
python main.py
python main.py --ask
```

The first command syncs changed articles to OpenAI. The second asks the sample question below.

The [Python splitter](src/cleaner.py#L114-L133) favors section breaks and keeps the title and source URL in each chunk. The 20 most recently updated articles in the [original 50](docs/live-sync-50.log) averaged 863 words. With up to **60 words of overlap**, a **450-word cap** produced 54 chunks versus 62 at 400. At 450, raising the overlap limit from 30 to 60 words let all 34 adjacent pairs share body text, up from 29, without adding chunks.

## Daily job

[GitHub Actions](https://github.com/thinh1311ss/HW-NPT/actions/workflows/daily.yml) runs daily at 02:17 UTC with the `API_KEY` secret. The [daily job logs](https://github.com/thinh1311ss/HW-NPT/actions/runs/50203427046/job/154830068703) show the manual test skipped all 200 unchanged articles.

## Playground test

**How do I add a YouTube video?**

Use `gpt-6-luna`, the [system prompt](src/config.py#L12-L16) and File Search with `kb-npt-sync-v1`. The [YouTube guide ranked 164th](docs/live-sync.log#L9) by last update, so only the larger sample included it.

| [50 articles · 145 chunks](docs/live-sync-50.log#L59) | [200 articles · 483 chunks](docs/live-sync.log#L218) |
| --- | --- |
| [![Playground answer citing AI Connector](docs/playground-youtube.png)](docs/playground-youtube.png) | [![Playground answer citing the YouTube guide](docs/playground-youtube-200.png)](docs/playground-youtube-200.png) |
| **Partial.** Missing setup steps. | **Correct.** Four steps and [two citations](docs/assistant-check.md). |

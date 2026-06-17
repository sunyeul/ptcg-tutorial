# PTCG Simulation

[English](README.md) | 日本語

Kaggle CABT (Card And Battle Tournament) 環境を使った Pokemon TCG バトル
シミュレーションプロジェクトです。このリポジトリには、Python 製のプレイヤー
エージェント、デッキ検証ツール、バトル実行コマンド、リプレイ確認ツールが含ま
れています。

## 重要なプラットフォーム注意点

CABT のネイティブエンジン (`cg/libcg.so` / `cg/cg.dll`) は Linux x86-64 向けの
バイナリです。macOS でバトルを実行する場合は Docker を使ってください。

```bash
task battle:docker PLAYER_A=random PLAYER_B=random
```

普段は `task battle:run` を使うと、macOS では Docker、Linux ではネイティブ実行
が自動で選ばれます。

## 必要なもの

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- [Task](https://taskfile.dev/)
- Docker (macOS でバトルを実行する場合に必須)

## クイックスタート

依存関係をインストールします。

```bash
task install
```

開発用依存関係も含めてインストールします。

```bash
task install:dev
```

プラットフォームを自動判定してバトルを実行します。

```bash
task battle:run PLAYER_A=random PLAYER_B=random
```

Docker を明示してバトルを実行します。

```bash
task battle:docker PLAYER_A=random PLAYER_B=random
```

リプレイは `output/<match-id>/` に保存されます。

## 初期 asset setup

リプレイ表示に必要な一部のファイルはローカルで生成され、git には含まれません。

- `data/raw/` - `JP_Card_Data.csv` を含む Kaggle competition data
- `data/card_images/` - replay viewer で使うカード画像
- `ptcg/cabt/assets/NotoSansJP-subset.ttf` - replay UI 用の日本語 subset font

`.env.example` を `.env` にコピーし、Kaggle competition name と Kaggle 認証情
報を設定してください。

```bash
cp .env.example .env
```

```bash
COMPETITION_NAME=pokemon-tcg-ai-battle
KAGGLE_API_TOKEN='{"username":"<kaggle-username>","key":"<kaggle-api-key>"}'
```

`KAGGLE_API_TOKEN` には、download した `kaggle.json` の内容、またはそのファイル
への path を指定できます。Kaggle 標準の `KAGGLE_USERNAME` と `KAGGLE_KEY` 環境
変数を使っても構いません。

次のコマンドで必要な asset をまとめて準備できます。

```bash
task setup:assets
```

このコマンドは、次の手順を順番に実行します。

```bash
task data:download        # data/raw に competition data を download
task data:extract-images  # data/card_images に card image を抽出
task data:build-jp-font   # replay HTML 用の日本語 subset font を生成
```

Kaggle data が更新された場合や、ローカルの replay asset を再生成したい場合は、
この setup をもう一度実行してください。

## リプレイを確認する

最新リプレイのサマリーを表示します。

```bash
task episode:summary
```

保存済みリプレイを一覧表示します。

```bash
task episode:list
```

特定の match id を指定してサマリーを表示します。

```bash
task episode:summary MATCH=<match-id>
```

序盤のターンだけを表示します。

```bash
task episode:summary MAX_TURN=3
```

## プレイヤー

各プレイヤーは `players/<name>/` に配置し、次のファイルを用意します。

- `agent.py` - CABT のエントリポイント。`def agent(obs_dict: dict[str, Any]) -> list[int]` を公開する
- `deck.csv` - 60 枚ちょうどのカード ID。1 行に 1 ID
- `strategy.py` - 任意。複雑なプレイヤーや移植したロジックで使う

このリポジトリには、デフォルトのサンプルプレイヤーとして `players/random` が含
まれています。

ゲーム開始時、CABT は選択データなしで agent を呼び出します。その場合、agent は
デッキを `list[int]` として返す必要があります。ゲーム中は `obs.select.option`
へのインデックスを返します。返すリストの長さは `select.minCount` 以上
`select.maxCount` 以下で、重複したインデックスは使えません。

### プレイヤーを検証する

検証コマンドは CABT のネイティブエンジンを import しないため、macOS でもそのま
ま実行できます。

```bash
task player:validate NAME=random
```

すべてのプレイヤーを検証します。

```bash
task player:validate:all
```

### プレイヤーを作成する

最小構成のプレイヤーを作成します。

```bash
task player:scaffold NAME=<name>
```

`agent.py` のラッパーと編集用の `strategy.py` を持つ、移植向けのプレイヤーを作
成します。

```bash
task player:scaffold NAME=<name> MODE=ported
```

既存プレイヤーをコピーして作成します。

```bash
task player:scaffold NAME=<name> FROM=random
```

検証と Docker でのスモークバトルをまとめて実行します。

```bash
task player:smoke NAME=<name> OPPONENT=random
```

## デッキ読み込みルール

`deck.csv` は現在の作業ディレクトリではなく、プレイヤーファイルからの相対パス
で読み込んでください。

```python
from pathlib import Path

from ptcg.battle.deck import load_deck

_DECK = load_deck(
    Path(__file__).parent / "deck.csv",
    fallbacks=(Path("/kaggle_simulations/agent/deck.csv"),),
)
```

Kaggle に提出された agent は `/kaggle_simulations/agent/` にコピーされるため、
この fallback パスが必要です。

## プロジェクト構成

```text
cg/              CABT ネイティブエンジンの binding と型付き API wrapper
players/         プレイヤー agent と deck
ptcg/battle/     バトル実行、プレイヤー読み込み、リプレイ出力
ptcg/cabt/       CABT プラットフォーム確認とリプレイ renderer patch
ptcg/episode/    リプレイ parser と CLI summary tool
scripts/         プレイヤー作成、検証、Docker、データ関連 utility
tests/           Unit tests
output/          生成されたバトルリプレイ
```

## 設定

実行時設定は `pydantic-settings` を通じて `PTCG_` prefix の環境変数から読み込ま
れます。デフォルトでは、このリポジトリを基準にしたパスが使われます。

- `PTCG_DEFAULT_PLAYER`
- `PTCG_PROJECT_ROOT`

Kaggle 関連の workflow では、`.env.example` をコピーして次を設定してください。

```bash
COMPETITION_NAME=pokemon-tcg-ai-battle
KAGGLE_API_TOKEN='{"username":"<kaggle-username>","key":"<kaggle-api-key>"}'
```

## 開発コマンド

```bash
task lint       # ruff check
task format     # ruff format + autofix
task typecheck  # pyright
task test       # pytest
```

## データ utility

competition data を `data/raw` にダウンロードします。

```bash
task data:download
```

カード画像を `data/card_images` に抽出します。

```bash
task data:extract-images
```

日本語 replay font subset を生成します。

```bash
task data:build-jp-font
```

## トラブルシューティング

- macOS で `CabtNativeLibError` が出る場合: `task battle:docker` または
  `task battle:run` を使ってください。
- `deck.csv must contain 60 cards`: デッキが空行を除いて 60 行ちょうどか確認し
  てください。
- `player Python files appear to load deck.csv from the current working directory`:
  `Path(__file__).parent / "deck.csv"` で読み込んでください。
- Docker image が古い場合: `task docker:build` で rebuild してください。

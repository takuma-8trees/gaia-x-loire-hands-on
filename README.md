# Gaia-X LoireをWizardで触るハンズオン

> **検証状況（2026-11-27）**：LEI照会モックへの切り替えは実装済みで、モック単体テストは成功しています。WSLの応答不良により、切り替え後のNotary・Compliance・Wizardの通し検証は未完了です。既存の成功画面と2026-11-13の検証結果は切り替え前のものです。この変更のリリースタグは未発行です。

公式Wizardをローカル向けに調整し、登録番号VCの取得 → ブラウザ署名 → Loire検証 → Compliance Credentialの取得を体験するラボです。公式GXDCHによる認証を取得する環境ではありません。登録番号照会だけをGLEIF互換のローカルモックに置き換え、NotaryのVC発行・署名とComplianceの検証は公式実装で行います。

![Wizardでの取得結果](docs/images/wizard-success.png)


## ディレクトリ構成

```text
gaia-x-loire-hands-on/
├── setup.sh                 # 初期化の入口（ルートで実行）
├── README.md
├── docs/                    # 記事案・検証記録・画像・イメージdigest
├── src/                     # ハンズオンを構成するソースコード
│   ├── setup.py             # 公式ソース取得と初期化
│   ├── init.py              # ローカルPKI・Compose生成
│   ├── prepare-wizard.py    # Wizardのローカル向け変更
│   ├── probe.py             # API動作確認
│   ├── verify-download.py   # ダウンロードしたVCの署名確認
│   ├── lei-mock/            # LEIコード照会用テストサーバーとテスト
│   ├── upstream/            # setupが取得する公式ソース（自動生成）
│   └── wizard/              # setupが展開・調整するWizard（自動生成）
└── run/                     # 実行環境・証明書・VC（自動生成）
    ├── compose.json        # 鍵を含むためGit管理しない
    ├── Caddyfile
    ├── private/             # 秘密鍵・証明書
    ├── public/              # DID文書
    ├── registry/            # ローカル信頼設定
    └── evidence/            # API検証・ダウンロードしたVC
```

`src/upstream/`、`src/wizard/`、`run/` の生成物はGit管理しません。Dockerfileは使用せず、Wizard・LEIモックは固定したNodeイメージ上で、Compliance・Notary・Registry等は公式等の固定イメージ上で起動します。

## 前提

- Linux、またはWindowsのWSL。実測はUbuntu 24.04 / ARM64 / Docker 28.4.0。
- Docker EngineとCompose v2、Git、Python 3.12、curl。
- Pythonのcryptography。Ubuntuでは `sudo apt-get install python3-cryptography`。未導入ならpython3-venvを用意するとsetupが専用venvに41.0.7を導入します。
- GitLab・コンテナレジストリ・npm・w3idへ接続できること。
- localhostの18443、18444番ポートが空いていること。

Windowsでは以下のコマンドをWSLターミナルで実行してください。検証中はターミナルを開いておきます。AMD64での一連の実行は未確認です。

## 1. 取得と準備

```sh
git clone https://github.com/takuma-8trees/gaia-x-loire-hands-on.git
cd gaia-x-loire-hands-on
sh setup.sh
```

setupが固定コミットの公式ソースを取得し、Wizardのローカル向け調整、試験用鍵・証明書・DID、Registry設定、run/compose.jsonを生成します。ソースを手で編集する必要はありません。生成鍵は再実行でも保持します（有効期間30日）。

## 2. 起動

```sh
docker compose -f run/compose.json up -d
docker compose -f run/compose.json logs -f --tail 20 wizard
```

初回はnpm依存の導入と画面のコンパイルが走ります。`ready - started server`が出たら、ブラウザで [Wizard](http://localhost:18444/) を開いてください。`Ctrl+C`はログ追従だけを終了します。

## 3. Wizardを操作する

1. **Start**。自前鍵モードは初期状態で選択済みです。
2. **Legal Person**に以下を入力し、Next。

   | 項目 | 入力値 |
   |---|---|
   | Legal name | `Example Lab Organization (fictional)` |
   | 登録番号種別 | `leiCode` |
   | 登録番号 | `00000000000000000000` |
   | LRN VC ID | `https://gx.localhost/participant/lrn-ui.json` |
   | Headquarter / Legal address | 両方 `FR — France` |

   架空組織とテスト専用番号（ゼロ20桁）を使います。この番号は実際に発行されたLEIではありません。NotaryはローカルのLEI照会モックに問い合わせ、実際に署名付きVCを発行します。
3. **Terms & Conditions**で、ラボ内の試験チェックを入れてNext。画面上部にLOCAL LAB表示があることを確認してください。
4. **Identity**はDID・Verification Method・VC IDの初期値を使いNext。
5. **Private key**で `Load generated LAB key (test only)` → Next。自分の実運用鍵を入力する必要はありません。
6. **Sign**でSign → Next。LegalPersonとIssuer（T&C）のVCをブラウザで署名します。
7. **Compliance Check**で3つのVCを選択した状態のままSubmit。
8. `LOCAL LAB: Loire`のCompliance Credentialが表示されたら、**Download all credentials**でZIPを保存します。4つのVCが含まれます。VPは画面内の個別ダウンロードから取得できます。

Identityに入力するURLはVCの識別子です。今回の手動指定URLへVC本体が自動公開されるわけではありません。

## 4. 結果を確かめる

ZIPをこのリポジトリの `run/evidence/wizard-download/` に展開して実行します。

```sh
.venv/bin/python src/verify-download.py
```

4つすべてに `PS256 verified` と出れば、今回生成した公開鍵に対応する署名と発行者の一致を確認できています。Compliance Credentialの型とIDも確認します。これは公式の適合認証を追加で行うツールではありません。

| ファイル | 署名者 |
|---|---|
| LegalPerson.jwt | participant（ブラウザ） |
| Issuer.jwt | participant（ブラウザ） |
| LegalRegistrationNumber.jwt | Notary |
| Compliance Verifiable Credential.jwt | Loire |

任意のAPI確認（画面操作の代替テスト）:

```sh
.venv/bin/python src/probe.py --notary
```

正常201、署名改ざん400、legalAddress欠落400、未信頼CA400が期待値です。結果はrun/evidence/に保存します。

## 5. 停止・再開

```sh
docker compose -f run/compose.json stop
docker compose -f run/compose.json start
```

コンテナを削除する場合は `docker compose -f run/compose.json down`。鍵と取得ソースはディレクトリに残ります。他のプロジェクトをまとめて削除する操作は不要です。

## 構成と版

```mermaid
flowchart LR
  B[ブラウザ: Wizard入力・参加者署名] --> G[Caddy]
  G --> W[Wizard]
  W --> N[Notary]
  N --> E[ローカルLEI照会モック]
  G --> C[Loire Compliance]
  C --> R[Registry]
  C --> M[Memgraph]
  C --> G
  G --> D[静的DID・証明書]
  R --> T[ラボ用信頼リスト]
```

7コンテナです。追加のlei-mockは固定済みNodeイメージで実行します。Pythonは初期化とテストにだけ使用します。Meta-RegistryとDispatcherは含めません。ブラウザはlocalhostのHTTP、内部DID解決等は生成CAを信頼したTLSで通信します。公開ポートはloopback限定です。

| 対象 | 固定版 |
|---|---|
| Wizard | v2.3.0 / `3553545a2140658f9dc5129ce0025fff7b9dd119` |
| gx-compliance | v2.16.0 |
| Registry | v2.14.0 |
| Notary | v2.11.0 |
| Memgraph | 3.9.0 |
| Caddy / Node | 2.8 / 22-alpine（取得時digest固定） |

[イメージdigest](docs/image-digests.jsonl)を使ってComposeを生成します。npm依存は公式package-lock.jsonを使います。probe用公式fixtureもsetupが固定コミットから取得します。

## ラボ向けの調整

`prepare-wizard.py`が接続先、Clearing House候補、DID解決先、入力初期値、テスト鍵読み込みボタン、ラボ表示を調整します。また、Notary proxyが不要な鍵生成providerを初期化しないようimportを分離します。公式のブラウザ署名処理とLoire本体の検証処理は変更していません。想定したソースに一致しない場合、パッチはエラーで停止します。

`init.py`はテストCA・鍵・DIDを生成します。Loireはproduction=true。RegistryにラボCAとラボNotaryを登録しており、署名・証明書・Notary信頼確認を無効化していません。ただし静的な試験用信頼リストを使うため、IPFS配布や公式署名付き信頼リストの検証は対象外です。試験証明書のEV policy OIDは実際のEV認証を意味しません。

**秘密鍵、鍵を含むcompose.json、公式ソース取得先、ダウンロードしたVC等は.gitignoreで除外します。** 信頼設定・鍵を共有する運用や、本番への転用は想定していません。

## 外部依存とトラブル対応

- NotaryのLEI照会先はローカルのlei-mockです。モックは外部へ通信できない内部ネットワーク上で、指定のテスト番号だけに200、その他の番号に404を返します。GLEIFへのフォールバックはありません。VAT ID・EORI等はこのラボの対象外です。
- ontology/SHACLはw3idのdevelopment参照が残ります。完全オフラインでも、全依存が不変の構成でもありません。イメージ固定だけで将来の同一結果を保証するものではありません。
- RegistryのIPFS接続エラーはこの静的ラボ設定では発生します。信頼リストが読めるかはprobeで確かめてください。
- 起動直後の502は、まずWizardのreadyを待ってから再度開いてください。UIは502をrate limitと表示する場合があります。
- ソース変更がWSL共有フォルダ越しに検出されない場合: `docker compose -f run/compose.json restart wizard`。
- ポート競合時はsetup前に `export GAIA_HTTP_PORT=18544 GAIA_HTTPS_PORT=18543 GAIA_LAB_PROJECT=gaiax-loire-other` を設定。probeにも同じ環境変数を引き継ぎ、UIは指定したHTTPポートで開きます。

## 出典・検証記録

- [公式Wizardソース（固定コミット）](https://gitlab.com/gaia-x/lab/wizards/compliance-wizard/-/tree/3553545a2140658f9dc5129ce0025fff7b9dd119): EPL-2.0。取得先のLICENSEを維持します。
- [公式Loire構成説明](https://gitlab.com/gaia-x/lab/gxdch/-/blob/main/README-loire.md)
- [実測結果と制約](docs/verification.md)
- [記事のたたき](docs/article-draft.md)

公式ソースは本リポジトリへ転載せず、setup時に取得します。各取得物・イメージのライセンスはそれぞれの配布元に従います。

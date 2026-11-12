# Loire + Wizard ローカル検証ラボ

2026-11-13、Windows / WSL Ubuntu 24.04 / aarch64 / Docker 28.4.0で検証。
目的は、Wizardで入力・ブラウザ署名し、Notaryの登録番号VCを添えてLoireに送り、Compliance Credentialを取得すること。公式認証を取得する構成ではない。

## 検証済み構成

```mermaid
flowchart LR
  B[ブラウザ: Wizard入力・参加者署名] --> G[Caddy]
  G --> W[Wizard v2.3.0]
  W --> N[Notary v2.11.0]
  N --> E[外部GLEIF: LEI照会]
  G --> C[Loire gx-compliance v2.16.0]
  C --> R[Registry v2.14.0]
  C --> M[Memgraph 3.9.0]
  C --> G
  R --> T[ラボCA・信頼済みNotaryリスト]
  G --> D[静的DID・証明書]
```

6コンテナ。Pythonは初期化と検証に使用し、Issuerサービスとしては動かさない。Meta-RegistryとDispatcherは含めない。DID・証明書はこの署名検証経路では必要なので初期化する。

Wizardは公式v2.3.0（commit `3553545a2140658f9dc5129ce0025fff7b9dd119`）を基に、`prepare-wizard.py`でローカル接続先、DID解決、初期値、使い捨て鍵読み込み、ラボ表示を追加。Notary proxyのimportを独立させ、未使用のサーバー鍵生成機能の初期化を避けた。ブラウザ署名の実装は変更していない。WizardのLICENSEはEPL-2.0。

## 起動

WSL内でこのディレクトリへ移動する。Docker、Git、Python 3、`cryptography`が必要（検証時41.0.7）。初回のWizardソース取得は次のとおり。

```sh
git clone --branch v2.3.0 --depth 1 https://gitlab.com/gaia-x/lab/wizards/compliance-wizard.git wizard
git -C wizard rev-parse HEAD
python3 prepare-wizard.py
python3 init.py
docker compose -f compose.json up -d
docker compose -f compose.json logs -f --tail 20 wizard
```

すでにwizardディレクトリがある場合、cloneは不要。Next.jsのreadyを待ち、Windowsブラウザで http://localhost:18444/ を開く。初回はnpm ciが実行される。WSLが停止するとサービスも停止するため、検証中はWSLターミナルを開いておく。Windows共有フォルダ上のソース更新を検出しない場合はwizardだけを再起動する。

公開ポートはloopback限定。内部TLSは生成したCAで検証し、Windowsへルート証明書をインストールしない。ブラウザはlocalhostのHTTP経由。生成されるprivate/とcompose.jsonにはテスト秘密鍵を含むためGitには入れない。鍵の有効期間は30日。実運用の鍵を入力しない。

## 実際に通した画面操作

1. Start。自前鍵モードを選択した状態で進む。
2. Legal Person: 法人名 `OVH (local integration test)`、leiCode `9695007586GCAKPYJ703`、LRN VC ID `https://gx.localhost/participant/lrn-ui.json`、本店・登記所在地ともFR。これは公開LEIを使ったラボ試験であり、その法人の代理として公式申請するものではない。
3. ラボ内のTerms & Conditions試験チェックを入れる。
4. Identity: 自動入力されたparticipantのDID、#key-1、3つのVC IDを使用する。
5. Private key: `Load generated LAB key (test only)` → Next。
6. Sign → Next。参加者のLegalPersonとIssuer（T&C）の2つをブラウザ署名する。
7. 3つのVCを選択した状態でSubmit。`LOCAL LAB: Loire`のCompliance Credentialが表示される。
8. Download all credentialsでZIPを保存する。ZIPは4つのVCを含む（VPは別のDownload credentialで取得可能）。

## 成果と確認

`evidence/wizard-success.png`に画面、`evidence/wizard-credentials.zip`にUIから取得した4つのJWT、`evidence/wizard-signatures.json`に署名検証結果を保存。
ZIPを`evidence/wizard-download/`へ展開して `python3 verify-download.py` を実行すると、それぞれのPS256署名とissuerを確認できる。

| 成果 | 発行・署名者 | 実測 |
|---|---|---|
| LegalPerson | ブラウザのparticipant鍵 | 署名検証成功 |
| Issuer（T&C） | ブラウザのparticipant鍵 | 署名検証成功 |
| LeiCode | Notary | 署名検証成功 |
| ParticipantComplianceCredential | Loire | 署名・ID・型検証成功 |

返却値はengineVersion `2.16.0`、rulesVersion `CD4.0.0`、labelLevel `SC`。Loireの呼称だけから特定の年次仕様への適合を推定しない。

API試験では正常201、署名改ざん400、legalAddress欠落400、未信頼CA400を確認（`evidence/results.json`）。`probe.py --notary`は兄弟ディレクトリ`gaia-x-loire-review`の公式fixtureを使用する。再取得する場合は https://gitlab.com/gaia-x/lab/compliance/gx-compliance.git をcloneしcommit `1574cd8d503f0b7046690850fe36d1c672a94e04`に固定する。probeはデプロイするサービスではない。

## 記事化に残す制約

- `production=true`でLoireを動かし、署名やNotary信頼確認を無効化していない。
- Registryには独自ラボCAとNotaryを登録。静的な試験用信頼リストを使い、IPFS取得や公式署名付き信頼リストの検証はこのラボの対象外。試験証明書のEV policy OIDは実際のEV認証を意味しない。
- GLEIF照会、w3idのdevelopment ontology/SHACL取得は外部通信。完全オフラインではなく、developmentの将来変更の影響もある。記事公開前にschema固定方法を整える。
- イメージタグはinit.pyに記載。実測digestは`evidence/image-digests.jsonl`。配布版はこれらの固定と、依存fixtureの同梱方法を整理する。
- 現環境での画面一貫検証は完了。新規cloneだけからの再現試験・GitHub公開は未実施。

停止は `docker compose -f compose.json stop`。既存の他プロジェクトは操作しない。

# Gaia-Xを触ってみる ― LoireとWizardでCredentialの発行・検証を体験する

> 記事のたたき。ローカルラボでの実測をもとにした原稿です。

## 1. はじめに

データスペース関連のソフトウェアを実際に動かして紹介するシリーズ。今回はGaia-Xのコンポーネントを使って、参加者の情報を入力し、署名し、検証結果を受け取るところまで試してみます。

Gaia-Xを調べると、GXDCH、Credential、Notary、Registryなど、いろいろな名前が出てきます。説明を読むだけでは、それぞれがどこで登場するのか、少しつかみにくいと感じました。そこで今回は、ブラウザーから操作できるWizardを入口にして、一連の処理を手元で動かしてみます。

最初に扱うのはLoireの構成です。Docker Composeで必要なサービスを起動し、WizardからCompliance Credentialを取得します。手順で使う資材は[GitHub](https://github.com/takuma-8trees/gaia-x-loire-hands-on)に置きました。

今回は独自の試験用証明書と信頼設定を使うローカルラボです。公式GXDCHから認証を取得する手続きとは区別して読んでください。

## 2. この記事の想定読者

- データスペースの概要を知っていて、Gaia-Xのソフトウェアを触ってみたい方
- GXDCHが何を検証し、どのような結果を返すのか確かめたい方
- Docker Composeとブラウザーを使ってハンズオンを進められる方

データスペースそのものの説明は、以前の記事「[僕らの仕事を楽にするかもしれないデータスペースという技術](https://zenn.dev/nttdata_tech/articles/268a88d2f75527)」をご覧ください。この記事では、GXDCHとの関係に絞って紹介します。

## 3. GXDCHとデータスペースの関係

組織をまたいでデータをやり取りするとき、通信の仕組みに加えて、相手がどのような組織なのか、どのような情報を表明しているのかを確かめる仕組みが必要になります。

Gaia-X Digital Clearing House（GXDCH）は、Gaia-Xのルールに対する適合性の検証を提供する仕組みです。Gaia-Xが定める検証コンポーネントを実行するノードとして、参加者やサービスの情報を検証します。[Gaia-XのGXDCH説明](https://gaia-x.eu/services-deliverables/digital-clearing-house/)

データ交換を行うコネクタと組み合わせて考えると、今回は「交換の相手について、検証可能な情報を用意する」側の処理を触ることになります。今回取得するCredentialだけで、データ転送や個々のデータスペースへの参加手続きまで完了するわけではありません。

## 4. 今回使うLoireとWizard

今回はLoire向けのCompliance、Registry、Notaryを使います。DanubeのMeta-RegistryやDispatcherは扱わず、参加者情報を検証する経路に絞ります。[公式のLoire構成説明](https://gitlab.com/gaia-x/lab/gxdch/-/blob/main/README-loire.md)

操作には、Gaia-Xが公開しているParticipant Credential Wizardを使います。組織情報の入力、署名、Complianceへの提出を段階的に進められるUIです。APIのパラメーターを一つずつ組み立てる前に、全体の流れを把握できます。[公式Wizard](https://wizard.lab.gaia-x.eu/development)

ハンズオン資材では、Wizard v2.3.0の接続先をローカル環境に合わせ、試験用DIDなどの初期値とテスト鍵の読み込みボタンを追加しました。この準備はスクリプトが行います。読者がWizardのソースを修正する作業はありません。ブラウザーでの署名処理とLoire本体の検証処理は、公式実装を使っています。

## 5. Credentialが発行・検証される流れ

ここで出てくるVerifiable Credential（VC）は、発行者の署名を検証できる情報です。複数のVCを検証先へ提出するためにまとめたものを、Verifiable Presentation（VP）と呼びます。

今回の操作では、次の順で処理が進みます。

1. Wizardに組織名、登録番号、所在地を入力します。
2. Notaryが登録番号を照会し、登録番号のVCを発行します。
3. 組織情報とTerms & Conditionsに関するVCを、参加者の鍵でブラウザー内で署名します。
4. これらをVPとしてLoireのComplianceへ送ります。
5. Complianceが署名、信頼設定、必要な項目などを検証し、結果をCompliance Credentialとして返します。

```mermaid
sequenceDiagram
  actor U as 操作者
  participant W as Wizard / ブラウザー
  participant N as Notary
  participant C as Loire Compliance
  participant R as Registry
  U->>W: 組織情報・登録番号を入力
  W->>N: 登録番号VCを要求
  N-->>W: Notary署名付きVC
  W->>W: 参加者VCとVPを署名
  W->>C: VPを提出
  C->>R: 証明書・Notaryの信頼を確認
  C->>C: 署名・項目・ルールを検証
  C-->>W: Compliance Credential
```

図1：今回体験する発行・検証の流れ。登録番号の外部照会やDID解決の通信は省略しています。

DIDは、署名に対応する公開鍵の情報を参照するために使います。今回はdid:web形式のDIDと証明書を初期化時に生成・配置します。秘密鍵やDIDの作成手順を個別に追わなくても、画面操作を進められるようにしました。

## 6. ハンズオンの構成

今回起動するのは6つのコンテナです。

| コンポーネント | 役割 | 検証した版 |
|---|---|---|
| Wizard | 入力画面とブラウザー署名の提供 | v2.3.0 |
| Notary | 登録番号の照会とVC発行 | v2.11.0 |
| Loire Compliance | 提出情報の検証と結果VC発行 | v2.16.0 |
| Registry | 信頼する証明書・Notaryの情報を提供 | v2.14.0 |
| Memgraph | Complianceが使用するグラフDB | 3.9.0 |
| Caddy | 接続先の振り分けとDID・証明書の公開 | 2.8 |

```mermaid
flowchart LR
  B[ブラウザー] --> G[Caddy]
  G --> W[Wizard]
  W --> N[Notary]
  N --> E[外部GLEIF]
  G --> C[Loire Compliance]
  C --> R[Registry]
  C --> M[Memgraph]
  C --> G
  G --> D[DID・証明書ファイル]
```

図2：ハンズオンの構成。ブラウザーからはlocalhostのWizardを操作します。

Pythonは、初期化と結果確認のスクリプトに使います。参加者のIssuerサービスとして起動するPythonコンテナはありません。参加者の署名はWizardのブラウザー処理、登録番号の署名はNotary、検証結果の署名はComplianceが担当します。

実行環境はWindows上のWSL Ubuntu 24.04、ARM64、Docker 28.4.0です。Docker Compose v2、Git、Python 3.12、cryptography、curlを用意してください。前提パッケージの導入方法と細かな設定は[README](../README.md)にまとめています。

## 7. 実際に動かしてみる

### 7.1 資材を取得し、準備する

WSLまたはLinuxのターミナルで実行します。

```sh
git clone --branch v0.1.0 https://github.com/takuma-8trees/gaia-x-loire-hands-on.git
cd gaia-x-loire-hands-on
sh setup.sh
```

準備スクリプトが、固定した公式ソースの取得、ローカル向けの調整、テスト用鍵・証明書・DIDの生成を行います。

### 7.2 コンテナを起動する

```sh
docker compose -f compose.json up -d
docker compose -f compose.json logs -f --tail 20 wizard
```

Wizardのreadyログが出たら、[http://localhost:18444/](http://localhost:18444/)をブラウザーで開きます。最初のアクセスでは画面のコンパイルに少し時間がかかります。

### 7.3 組織情報と登録番号を入力する

Startを押して、Legal Personの画面に進みます。

| 項目 | 入力値 |
|---|---|
| Legal name | `OVH (local integration test)` |
| 登録番号の種類 | `leiCode` |
| 登録番号 | `9695007586GCAKPYJ703` |
| LRN VC ID | `https://gx.localhost/participant/lrn-ui.json` |
| Headquarter / Legal address | 両方ともFrance |

今回は、公開されているLEIを使ってNotaryの照会処理を試します。実際の組織を代理して公式環境に申請するものではありません。Nextを押すと、ローカルのNotaryがGLEIFへ照会してVCを発行します。

### 7.4 DIDと鍵を設定し、署名する

ラボ内のTerms & Conditions試験チェックを入れて進みます。IdentityのDID・Verification Method・Credential IDは、入力済みの値を使います。

Private keyでは **Load generated LAB key (test only)** を押してください。このラボのために生成した鍵が読み込まれます。自分の実運用の秘密鍵は使いません。

Sign画面でSignを押すと、組織情報とTerms & Conditionsに関するVCが署名されます。Nextを押すと、Notaryが発行したVCと合わせて3つのVCが表示されます。

### 7.5 Loireで検証し、結果を取得する

Compliance Checkで **Submit to a GXDCH for compliance checking** を押します。今回の資材では、提出先をローカルのLoireに固定しています。

成功すると、**LOCAL LAB: Loire**のCompliance Credentialが表示されます。

![ローカルLoireからCompliance Credentialを取得した画面](images/wizard-success.png)

図3：検証時の成功画面。participantの署名付きVPに対して、complianceが署名した結果を取得できました。

**Download all credentials**を押すと、4つのVCをまとめたZIPを取得できます。組織情報とT&Cはparticipant、登録番号はnotary、検証結果はcomplianceが発行者になっています。

検証時には、ZIP内の4つのJWTについて、署名と発行者を別途確認しました。手元でもZIPを `evidence/wizard-download/` に展開して次のコマンドを実行できます。

```sh
.venv/bin/python verify-download.py
```

今回の返却結果には、`gx:engineVersion: 2.16.0`、`gx:rulesVersion: CD4.0.0`、`gx:labelLevel: SC`が含まれていました。これらは今回動かしたラボの出力であり、公式GXDCHによる認証を意味しません。

正常系に加えて、APIによる試験では署名を改ざんした場合、legalAddressを欠落させた場合、信頼していないCAの鍵を使った場合が、それぞれ400で拒否されることも確かめました。

### 7.6 終了する

```sh
docker compose -f compose.json stop
```

再開するときは `docker compose -f compose.json start` を実行します。

## 8. おわりに

今回は、Wizardを使って組織情報を入力し、NotaryのVC取得、参加者の署名、Loireの検証までを手元で動かしました。画面に結果が出るだけでなく、誰がどの情報に署名しているのかを、取得したCredentialでも確かめられました。

ハンズオンでは試験用の信頼設定を使っています。また、登録番号のGLEIF照会とdevelopmentのスキーマ取得には外部依存が残ります。公式環境で使う証明書や信頼リストの運用とは分けて考える必要があります。

まずは今回の構成で、参加者の情報が署名・検証される流れを体験できればと思います。続く回では、今回外したDanube側のコンポーネントや、データスペースの仕組みと組み合わせる部分も扱っていく予定です。

> **編集メモ（2026-11-27）**：LEI照会モック版の通し検証は未完了です。以下は記事案であり、掲載した成功画面は変更前のv0.1.0のものです。公開前に再検証・画面差し替え・参照コミットの固定が必要です。

# GXDCHでデータスペースの信頼を支える仕組みを体験してみよう

## 1. 執筆の背景

約1年半前、私は「[僕らの仕事を楽にするかもしれないデータスペースという技術](https://zenn.dev/nttdata_tech/articles/268a88d2f75527)」というブログを書き、多くの方に読んでいただきました。

当時は、データスペースという言葉自体がまだあまり知られていませんでしたが、最近は状況が変わってきて、「データスペースで実務の課題を解きたい」と考える方も増えてきたように感じます。

そのため、「データスペースはなんとなく知っていて、触ったことがなくよく分からない」方を対象に、これまで私が貯めてきた知見をブログシリーズという形で残したいと思います。

第2回の今回は、組織情報などをルールに照らして検証し、その結果を返す **Gaia-X Digital Clearing House（以下、GXDCH）** を取り上げます。

## 2. この記事の想定読者

- ITの基礎的素養があり、データスペースのことをなんとなく知っているが、触ったことはない方
- 様々な分野でデータマネジメント・データ利活用を検討している方
- データスペースの中でも、信頼に関心がある方

:::details Appendix：データスペースを知るための参考資料
データスペースについてあまりご存じでない方は、以下の参考資料をご覧ください。

- [僕らの仕事を楽にするかもしれない「データスペース」という技術](https://zenn.dev/nttdata_tech/articles/268a88d2f75527)
- [データスペース - NTT DATA](https://www.nttdata.com/jp/ja/services/dataspace/)
- [データスペース社会実装への挑戦 - 東京大学とNTT DATAの研究・実証・教育活動](https://www.nttdata.com/jp/ja/trends/data-insight/2026/0205/)
- [企業間データ連携基盤に関するホワイトペーパー（2025年度版）を公開](https://www.nttdata.com/global/ja/news/topics/2025/093001/)
:::

## 3. この記事のゴール

- データスペースにおいて、なぜ信頼が必要なのかを理解する
- GXDCHが、信頼を判断するための情報をどのように検証するのかを理解する
- 自身の端末に、GXDCHのコンポーネントを使ったローカル環境（以下、ハンズオン環境）を構築する
- ハンズオン環境で、参加者情報の提出・検証・結果取得の一連の流れを体験する

今回は基本的な流れの理解を目的に、GXDCHのLoire世代の構成を使用します。

## 4. 背景：データスペースにおける信頼の重要性とGXDCHの役割

### 4.1 なぜデータ連携に信頼が必要なのか

一口に「データ連携」と言っても、連携する主体同士の関係性は様々です。データスペースでは、組織や分野、利害関係も異なる相手とのデータ連携を扱います。

こうした関係では、技術的に接続できることに加えて、「データをやり取りする相手として信頼してよいか」を判断する必要があります。その判断が難しければ、自身のデータが意図と異なる用途で利用されるのではないかという懸念から、共有をためらってしまうことにつながります。

### 4.2 Gaia-XおよびGXDCHの役割

Gaia-X AISBL（以下、Gaia-X）は、データスペースの参加者や、それらが提供するサービス・データが守るべきルール・基準と、その適合性を確認する仕組みである「Gaia-X Framework」を定める団体です。

GXDCHは、Gaia-X Frameworkへの適合性を検証するサービスを提供する仕組みです。
表1は、GXDCHにおける適合性検証の大まかな手順を示します。


| 手順 | 実行する主体 | やること |
| --- | --- | --- |
| 1 | 参加者 | 検証に必要な情報を作成・収集する |
| 2 | 参加者 | 作成・収集した情報をGXDCHに提出する |
| 3 | GXDCH | 参加者から提出された情報を検証し、合格すると結果を示すクレデンシャルを参加者に発行する |

表1：GXDCHによる適合性検証の手順

表1の手順を通して、参加者は検証に合格した証跡をクレデンシャルとして保持することができます。他の参加者と信頼関係を確認する際は、そのクレデンシャルを確認し合うことが、判断材料の一つとなります。
![データスペースにおけるGXDCHの大まかな役割](https://static.zenn.studio/user-upload/0d9973eba77d-20261126.png)

図1：データスペースにおけるGXDCHの大まかな役割

:::details Appendix：Gaia-X・GXDCHを詳しく知るための参考資料
- [Gaia-X公式：Digital Clearing House](https://gaia-x.eu/services-deliverables/digital-clearing-house/)
- [GXDCH v3についての解説記事](https://zenn.dev/nttdata_tech/articles/fc43fedbed0004)
:::

## 5. GXDCHの構成と適合性検証の流れ

本章では、まずGXDCHを構成する主なコンポーネントを紹介します。その後、XDCHでの具体的な検証の流れを説明します。

:::message
本章では、分かりやすさのため、「データスペースに参加する法人」の「Gaia-X Frameworkへの適合性の検証」を取り上げます。GXDCHはこのほかにも、参加者が提供するサービスの検証なども実施することが可能です。
:::

### 5.1 GXDCHのコンポーネント

GXDCHの中心となるコンポネントは、Compliance Service、Notary、Registryの3つです。それぞれの役割を表2に示します。

| コンポーネント | 役割 |
| --- | --- |
| Compliance Service | 提出された情報を検証し、Gaia-X Frameworkへの適合性を判定する |
| Notary | 法人登録番号などを情報源に照会し、確認結果を示すクレデンシャルを発行する |
| Registry | 信頼する発行者や証明書に関する情報、検証ルールなどを提供する |

表2：GXDCHを構成する主なコンポーネント

### 5.2 証拠の作成・収集

今回の検証を実施するには、参加者は表3の情報を **Verifiable Credential（以下、VC）** 形式で作成・収集し、そのうえでGXDCHに提出する必要があります。

| 名称 | 内容 | 作成・署名する主体 |
| --- | --- | --- |
| Legal Person Credential | 法人名や所在地などの組織情報 | 参加者自身 |
| Legal Registration Number Credential | 法人登録番号について確認した情報 | Notary |
| Terms and Conditions Credential | Gaia-Xの利用条件への同意 | 参加者自身 |

表3：今回の法人参加者の検証に必要なVC

このうち、「Legal Person Credential」と「Terms and Conditions Credential」は、参加者が作成します。それに対し、「Legal Registration Number Credential」は、提示された登録番号をNotaryが情報源への照会で確認できたら、Notaryが参加者に対して署名・発行します。


> **Appendix: Notaryが用いる法的実在性の根拠**
> Notaryは、番号の種類に応じて以下の情報源に照会します。今回のラボでは、このうちLEIの照会先だけをモックに置き換えます。
>
> | IDの種類 | 何を識別する番号か | 照会先 |
> |---|---|---|
> | **LEIコード** | 法人などの取引主体 | **GLEIF**の法人情報API |
> | **VAT ID** | 付加価値税の登録事業者 | 欧州委員会の**VIES** |
> | **EORI番号** | EUの通関手続きに関わる事業者 | 欧州委員会の**EORI検証サービス** |


### 5.3 適合性の検証と結果の発行

参加者は、5.2で作成・収集したVCを **Verifiable Presentation（以下、VP）** にまとめて署名し、Compliance Serviceへ提出します。

Compliance ServiceはRegistryの情報などを参照しながら、主に次の内容を確認します。

- VP・VCの署名が正しいこと
- 署名に使われた証明書が失効していないこと
- Notaryをはじめとする発行者が、信頼ある発行者としてRegistryに登録されていること
- VP・VCのデータの構造が条件を満たすこと
- VP・VCのデータに必須項目があること
- VC間の整合性など、その他のルールを満たすこと


すべての検証に合格すると、Compliance Serviceは検証対象と結果を示す **Compliance Credential** に署名して発行します。参加者が提出したVCとは別に、GXDCHによる検証結果を示すVCが新しく作られます。

```mermaid
sequenceDiagram
    participant P as 参加者
    participant N as Notary
    participant C as Compliance Service
    participant R as Registry
    P->>N: 登録番号の確認を依頼
    N-->>P: 登録番号VCを発行
    P->>P: 組織情報・同意のVCを作成して署名
    P->>C: 3種類のVCをVPにまとめて提出
    C->>R: 信頼情報・検証ルールを参照
    C->>C: 署名・項目・ルールへの適合を検証
    C-->>P: Compliance Credentialを発行
```

図2：情報の提出・検証・発行の流れ

:::details Appendix：DID・VC・VPを詳しく知るための参考資料
- [VCについてのブログシリーズ](https://zenn.dev/idroit/articles/749dec001436e7)
- [W3C：Verifiable Credentials Data Model v2.0](https://www.w3.org/TR/vc-data-model-2.0/)
- [W3C：Decentralized Identifiers（DIDs）v1.0](https://www.w3.org/TR/did-core/)
:::

## 6. ハンズオンの構成

今回のハンズオンでは、入力・署名・提出をブラウザーから進められる **Gaia-X Participant Credential Wizard（以下、Wizard）** を使い、5章の処理を体験します。

### 6.1 前提環境

以下のソフトウェアが利用できるLinux環境を用意してください。

| ソフトウェア | 用途 |
| --- | --- |
| Docker / Docker Compose v2 | コンテナの起動・管理（`docker compose`コマンドが利用できること） |
| Git | ハンズオン資材と公式ソースの取得 |
| Python 3.12 / cryptography | 初期化、鍵・証明書の生成 |
| curl | HTTP通信を使う確認処理 |

表4：ハンズオンの前提環境

筆者は、ARM64のWindows端末上のWSL Ubuntu 24.04、Docker 28.4.0で動作を確認しています。

ソース・スキーマの取得に外部接続を使うため、インターネット接続が必要です。また、端末の18443・18444番ポートが空いていることを確認してください。

### 6.2 ハンズオン環境の構成

起動するのは表5の7つのコンテナです。Pythonは初期化などのスクリプトに使い、参加者の署名はWizardのブラウザー処理が担当します。

| コンポーネント | 役割 | 検証した版 |
| --- | --- | --- |
| Wizard | 入力画面とブラウザー署名の提供 | v2.3.0 |
| Notary | 登録番号の照会とVC発行 | v2.11.0 |
| Compliance | 提出情報の検証と結果VC発行 | v2.16.0 |
| Registry | 信頼情報や検証ルールの提供 | v2.14.0 |
| Memgraph | Complianceが使用するグラフDB | 3.9.0 |
| Caddy | 接続先の振り分けとDID・証明書の公開 | 2.8 |
| LEI照会モック | 架空組織の固定データをGLEIF互換形式で返す | ハンズオン資材に同梱 |

表5：ハンズオンで用いるコンポーネント

```mermaid
flowchart LR
    B[ブラウザー] --> G[Caddy]
    G --> W[Wizard]
    W --> N[Notary]
    N --> E[ローカルLEI照会モック]
    G --> C[Compliance]
    C --> R[Registry]
    C --> M[Memgraph]
    C --> G
    G --> D[DID・証明書ファイル]
```

図3：ハンズオン環境の構成（主な通信経路）

:::message
今回は試験用の鍵と信頼設定を使うローカル環境です。登録番号の照会部分だけをモックに置き換え、NotaryによるVC発行・署名とComplianceによる検証は実際の実装を使います。公式GXDCHによる認証を取得するものではありません。また、検証用スキーマにはdevelopment版への外部参照が残るため、今後の変更により結果が変わる可能性があります。
:::

:::details Appendix：今回Loireを使う理由とDanubeとの関係
今回は、参加者情報の提出・検証・結果発行という基本的な流れに集中するため、Loire世代の構成を使います。

Danubeでは、複数のルール検証を扱う構成の中で、Gaia-X Frameworkへの適合性を検証する役割をLoire Extensionが担います。Meta-RegistryやDispatcherを含む構成は、続編で扱う予定です。

世代間の違いは、[GXDCH v3についての解説記事](https://zenn.dev/nttdata_tech/articles/fc43fedbed0004)をご覧ください。
:::

## 7. 実際に動かしてみる

ここからは、参加者として必要なVCを用意し、GXDCHに提出して検証結果を受け取ります。工程を表6に示します。

| 工程 | やること |
| --- | --- |
| ① 環境の起動 | 資材を取得・初期化し、コンテナを起動する |
| ② 情報の入力と署名 | 登録番号VCを取得し、組織情報と同意のVCを署名する |
| ③ 提出と結果の確認 | VCを提出し、検証結果と発行者を確認する |
| ④ 環境の停止 | コンテナを停止する |

表6：ハンズオンの工程

### 7.1 環境の起動

まず、WSLまたはLinuxのターミナルで次のコマンドを実行します。

```bash
git clone --branch main https://github.com/takuma-8trees/gaia-x-loire-hands-on.git
cd gaia-x-loire-hands-on
sh setup.sh
docker compose -f compose.json up -d
docker compose -f compose.json logs -f --tail 20 wizard
```

準備スクリプトが公式ソースの取得、ローカル向けの設定、試験用の鍵・証明書・DIDの生成を行います。初回は依存パッケージの導入に時間がかかります。

ログに`ready - started server`が出たら、ブラウザーで [http://localhost:18444/](http://localhost:18444/) を開きます。最初のアクセスでは画面のコンパイルに少し時間がかかります。

`Ctrl+C`でログの表示を終了しても、コンテナは動き続けます。WSLを利用する場合は、操作中はWSLターミナルを開いておいてください。

### 7.2 情報の入力と署名

本工程では、登録番号のVCを取得し、組織情報と同意のVCを作成・署名します。

#### 7.2.1 組織情報の入力と登録番号VCの取得

Wizardの画面上部に **LOCAL LAB** と表示されていることを確認し、**Start**を押します。自前の鍵を使うモードは初期状態で選択されています。

**Legal Person**の画面で表7の値を入力し、**Next**を押してください。

| 項目 | 入力・選択する値 |
| --- | --- |
| Legal name | `Example Lab Organization (fictional)` |
| 登録番号の種類 | `leiCode` |
| 登録番号 | `00000000000000000000` |
| LRN VC ID | `https://gx.localhost/participant/lrn-ui.json` |
| Headquarter / Legal address | 両方とも`FR — France` |

表7：Legal Person画面に入力する値

今回は架空の組織と、実際には発行されていないテスト専用番号（ゼロ20桁）を使います。Notaryは外部GLEIFではなく、同梱したLEI照会モックへ問い合わせます。モックからの応答を使ってNotaryが署名付きVCを発行すると、次の画面に進みます。

#### 7.2.2 同意情報・DID・鍵の設定

**Terms & Conditions**では、ラボ内の試験用チェックを入れて**Next**を押します。

**Identity**ではDID・Verification Method・Credential IDの入力済みの値を使い、**Next**を押してください。

**Private key**では、**Load generated LAB key (test only)**を押してラボ用の鍵を読み込み、**Next**を押します。実運用の秘密鍵は使いません。

#### 7.2.3 参加者の署名

**Sign**画面で**Sign**を押すと、組織情報と同意のVCがブラウザー内で署名されます。

署名の成功を確認して**Next**を押し、Notaryが発行した登録番号VCと合わせて3種類のVCが表示されていれば、提出の準備は完了です。

### 7.3 提出と結果の確認

本工程では、用意したVCをローカルのCompliance Serviceへ提出し、検証結果を確認します。

**Compliance Check**で3種類のVCが選択されていることを確認し、**Submit to a GXDCH for compliance checking**を押してください。

検証に合格すると、図4のように **LOCAL LAB: Loire** のCompliance Credentialが表示されます。

![ローカルLoireからCompliance Credentialを取得した画面](https://raw.githubusercontent.com/takuma-8trees/gaia-x-loire-hands-on/main/docs/images/wizard-success.png)

図4：Compliance Credentialを取得した画面

続いて、**Download all credentials**を押し、4種類のVCをまとめたZIPを保存します。画面の**View**表示と合わせて、表8の内容を確認してください。

| VC | 今回の発行者 | 確認する内容 |
| --- | --- | --- |
| LegalPerson | participant | 入力した法人名・所在地 |
| Issuer（T&C） | participant | 利用条件への同意 |
| LegalRegistrationNumber | notary | 確認された登録番号 |
| Compliance | compliance | 検証対象となったVCと検証結果 |

表8：取得したVCで確認する内容

最初の2つは参加者自身の表明、登録番号はNotaryが確認した情報、最後の1つはComplianceによる検証結果です。入力した情報が含まれ、これらの発行者と結果を確認できれば、ハンズオンは完了です。

### 7.4 環境の停止

確認が終わったら、Composeファイルのあるディレクトリで次のコマンドを実行します。

```bash
docker compose -f compose.json stop
```

このコマンドではコンテナや生成した鍵・設定は残ります。再開するときは、次のコマンドを実行してください。

```bash
docker compose -f compose.json start
```

初期化で生成する試験用証明書の有効期間は30日です。長期間空けて再実行する場合は、[README](https://github.com/takuma-8trees/gaia-x-loire-hands-on/tree/main)の前提を確認し、別ディレクトリに資材を取得して初期化してください。

## 8. まとめ、今後の執筆予定

今回は、データスペースにおける信頼の判断を支える仕組みとしてGXDCHを取り上げ、情報の提出・署名・検証・結果取得の一連の作業を体験しました。

参加者が表明する情報、Notaryが確認する情報、Complianceが検証した結果を分けて見ることで、GXDCHが何を確認してくれるのかを理解できます。この記事が、データスペースを実際の業務に役立てるための一歩になれば幸いです。

続編では、Danube側のコンポーネントを含む構成を扱う予定です。今後も、データスペースやその周辺技術について、実際に動かした知見を紹介していきたいと思います。

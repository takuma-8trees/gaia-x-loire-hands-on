# Gaia-X LoireをWizardで触るハンズオン

Gaia-X LoireをWizard経由で操作する学習用のハンズオン資材です。
詳しくはNTT DATA TECHの該当記事をご覧ください。

## 参考元

- [Gaia-X Compliance Wizard](https://gitlab.com/gaia-x/lab/wizards/compliance-wizard/-/tree/3553545a2140658f9dc5129ce0025fff7b9dd119)（固定コミット、v2.3.0ベース）
- [Gaia-X Compliance](https://gitlab.com/gaia-x/lab/compliance/gx-compliance/-/tree/1574cd8d503f0b7046690850fe36d1c672a94e04)（検証用fixtureの取得元）
- Gaia-X公式コンテナ：Registry v2.14.0、Compliance v2.16.0、Registration Number Notary v2.11.0。固定ダイジェストは [src/config/image-digests.jsonl](src/config/image-digests.jsonl) を参照。

## 既存ソフトウェアの利用範囲

公式Wizardのソースを取得してローカル向けに変更し、Registry・Compliance・Notaryは公式コンテナを利用します。Caddy、Memgraph、Node.jsも利用します。本リポジトリはGaia-Xの公式配布物ではありません。

## 本リポジトリでの変更・追加内容

- `src/prepare-wizard.py`：公式Wizardの接続先、DID解決、テスト鍵読み込み、画面表示等のローカル向け変更。ブラウザ署名処理は維持。
- `setup.sh`、`src/setup.py`、`src/init.py`：固定ソース取得、ローカルPKI・DID・構成の生成。
- `lei-mock/`、`src/lei-mock/`：LEI照会用のテストサービスとテスト。
- `src/probe.py`、`src/verify-download.py`：動作確認用資材。

生成する証明書・鍵・識別子は学習用であり、公式認証や実際のEV証明書を意味しません。本番利用を想定していません。

## ライセンス

公式Wizardおよびその改変部分（公式コード断片を含む `src/prepare-wizard.py` を含む）は [EPL 2.0](licenses/EPL-2.0.txt) の下で提供します。公式ソースは上記の固定コミットから取得し、変更は公開されているスクリプトによって適用します。上流の著作権表示・ライセンス表示を維持します。

独立したハンズオン実装（LEI Mock、構築・初期化・検証用スクリプトの独自作成部分）は [MIT License](licenses/MIT-LICENSE) の下で提供します。上流由来のコード、fixture、依存ソフトウェアおよびそれらの改変部分はMITの対象外であり、それぞれの元のライセンスが適用されます。

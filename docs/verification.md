# 検証記録

## 2026-11-27：LEI照会モックへの切り替え（通し検証未完了）

- モック単体テスト成功：既定の架空番号は200、未知番号・POST・ルートへの要求は404。
- Notaryの照会先、API検証スクリプト、README、記事案を更新。
- WSLが応答せず、変更後のCompose起動・Notary発行・Compliance検証・Wizard操作・新規clone再現は未確認。
- 以下の記録と既存スクリーンショットは切り替え前のv0.1.0の結果であり、モック版の動作確認ではない。

## v0.1.0の検証記録

実施日: 2026-11-13（JST）。Windows / WSL Ubuntu 24.04 / aarch64 / Docker 28.4.0 / Python cryptography 41.0.7。

## 確認したこと

- 既存ラボ: Wizard v2.3.0の画面操作でNotary発行、参加者署名、Loire提出、結果表示、ZIP取得まで完了。
- UIで取得した4つのJWTを別のPythonプロセスで検証。すべてPS256署名とissuerが一致。ComplianceのID・型も一致。
- 配布資材を別ディレクトリへ新規cloneし、setup.shで公式ソース・固定コミットを取得。初期のvenv前提不足を修正して準備成功。
- 新規cloneで独立した鍵・DID・信頼設定を生成。別Composeプロジェクト、HTTP18544/HTTPS18543で6コンテナを起動し、以下のAPI検証に成功。

| 入力 | HTTP | 確認した結果 |
|---|---|---|
| GLEIF照会経由のNotary VC | 200 | Notary署名付きJWT |
| 正常VP | 201 | ComplianceのPS256署名、issuer、ID一致 |
| ペイロード改ざん | 400 | signature verification failed |
| legalAddress欠落 | 400 | SHACL MinCountConstraintComponent |
| 未信頼CA | 400 | Invalid Certificate |

返却Credential: type `gx:ParticipantComplianceCredential`、engine `2.16.0`、rules `CD4.0.0`、label `SC`。

## 検証範囲の区別

新規cloneではsetup・起動・API正常/異常系を再確認した。画面一貫操作とUIダウンロード4署名の実証は同じ固定版・同じWizardパッチの先行ラボで行ったもの。新規cloneで画面一貫操作を再実施したという記録ではない。READMEの記載や記事執筆は、実証していない範囲への保証を意味しない。

コンテナはdocker image inspectで取得したRepoDigestsに固定。developmentのontology/SHACLと外部GLEIFは固定されておらず、将来の完全再現は未保証。AMD64、公式GXDCH接続、公式信頼リスト配布、実EV証明書・実法人としての申請は未検証。

秘密鍵・生成Compose・生のVC・ログは公開対象から除外。成功画面にはラボ生成のDIDと試験入力のみを掲載。

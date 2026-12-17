export const SITE_NAME = 'RefLens.io'
export const SITE_NAME_JA = 'レフレンズ'
export const SITE_URL = 'https://art.wawa-app.me/RefLens.io/'
export const HOME_TITLE = 'RefLens.io｜イラストの参考資料を整理・比較する無限キャンバス'
export const HOME_DESCRIPTION =
  'RefLens.io（レフレンズ）は、イラストやデザインの参考資料を集めて見比べられる無料のWebツールです。手元の画像やWebリンクをフォルダ・タグで整理し、構図や配色の資料を無限キャンバスに並べられます。'

export function publicSiteUrl(path: string) {
  return new URL(path.replace(/^\/+/, ''), SITE_URL).href
}

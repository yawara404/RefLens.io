import { defineNitroPlugin } from 'nitropack/runtime'
import { publicSiteUrl } from '../../utils/siteSeo'

const ROBOTS_TXT = `User-agent: *
Disallow: ${new URL(publicSiteUrl('api/')).pathname}

Sitemap: ${publicSiteUrl('sitemap.xml')}
`
const HOME_PATH = new URL(publicSiteUrl('')).pathname
const HOME_PATH_WITHOUT_SLASH = HOME_PATH.slice(0, -1)

export default defineNitroPlugin((nitroApp) => {
  nitroApp.hooks.hook('request', (event) => {
    const requestUrl = event.node.req.url || '/'
    const queryStart = requestUrl.indexOf('?')
    const url = queryStart === -1 ? requestUrl : requestUrl.slice(0, queryStart)
    const res = event.node.res

    if (
      (event.method === 'GET' || event.method === 'HEAD')
      && (url === '/' || url === HOME_PATH_WITHOUT_SLASH)
      && useRuntimeConfig(event).app.baseURL === HOME_PATH
    ) {
      const query = queryStart === -1 ? '' : requestUrl.slice(queryStart)
      res.statusCode = 301
      res.setHeader('Location', HOME_PATH + query)
      res.end()
    } else if (url === '/robots.txt') {
      res.statusCode = 200
      res.setHeader('Content-Type', 'text/plain; charset=utf-8')
      res.setHeader('Cache-Control', 'public, max-age=14400')
      res.end(ROBOTS_TXT)
    } else if (url === '/sitemap.xml') {
      const sitemapPath = new URL(publicSiteUrl('sitemap.xml')).pathname
      if (sitemapPath.startsWith(useRuntimeConfig(event).app.baseURL) && sitemapPath !== url) {
        res.statusCode = 301
        res.setHeader('Location', sitemapPath)
        res.end()
      }
    }
  })
})

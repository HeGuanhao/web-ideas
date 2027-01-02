// Create only the public site. The downloadable HTML and wallpaper stay unchanged.
const fs = require('node:fs')
const path = require('node:path')
const { createHash } = require('node:crypto')
const { root, build } = require('./build.cjs')
const url = 'https://heguanhao.github.io/web-ideas/redline/'
const dist = path.join(root, 'dist', 'pages')
const site = path.join(dist, 'redline')
const title = 'REDLINE · 破镜'
const description = '一场由你掌镜的 3D 公路短片。上滑驶来，轻点撞碎屏幕，下滑让碎片复原。'
const meta = `<title>${title}</title>
<meta name="description" content="${description}">
<link rel="canonical" href="${url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="zh_CN">
<meta property="og:title" content="${title}">
<meta property="og:description" content="${description}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${url}cover.jpg">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1600">
<meta property="og:image:height" content="900">
<meta property="og:image:alt" content="银发车手与黑色复古敞篷车">
<meta name="twitter:card" content="summary_large_image">`

function publish(file) {
  // When deploying an existing release, verify the complete single file first.
  const bytes = fs.readFileSync(file || build('lite'))
  if (file) {
    const checksums = fs.readFileSync(path.join(root, 'masters/SHA256SUMS.txt'), 'utf8')
    const hash = createHash('sha256').update(bytes).digest('hex')
    if (!checksums.split(/\r?\n/).includes(hash + '  REDLINE-lite.html')) throw Error('Unexpected REDLINE-lite.html checksum')
  }
  const page = bytes.toString('utf8').replace(/<title>.*?<\/title>/, () => meta)
    .replace('</main>', `  <a id="stills" href="stills.jpg">查看十二幅实机画面 ↗</a>
  <style>
    #stills{display:none;position:absolute;right:5%;top:max(5%,env(safe-area-inset-top));z-index:4;background:var(--paper);color:var(--ink);box-shadow:3px 3px var(--ink);padding:9px 14px;text-decoration:none}
    .broken #stills{display:block}
  </style>
  <noscript><style>#stills{display:block}</style></noscript>
</main>`)
  if (!page.includes(meta) || !page.includes('id="stills"')) throw Error('Missing share metadata or preview')
  fs.mkdirSync(site, { recursive: true })
  fs.writeFileSync(path.join(site, 'index.html'), page)
  fs.copyFileSync(path.join(root, 'art/scroll/Desktop.jpg'), path.join(site, 'cover.jpg'))
  fs.copyFileSync(path.join(root, 'art/scroll/Preview.jpg'), path.join(site, 'stills.jpg'))
  fs.writeFileSync(path.join(dist, '.nojekyll'), '')
  fs.writeFileSync(path.join(dist, 'index.html'), `<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
${meta}
<script>location.replace('./redline/' + location.search + location.hash)</script>
<noscript><meta http-equiv="refresh" content="0;url=./redline/"></noscript>
</head><body><a href="./redline/">${title}</a></body></html>\n`)
  console.log(site, Buffer.byteLength(page), url)
}
if (require.main === module) publish(process.argv[2])

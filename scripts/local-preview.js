// 本地预览时，让文章里写死的线上地址走本地。
//
// 文章里的站内链接和配图是 https://lucifer.ren/... 的绝对地址（公众号那边要用）。
// hexo server 渲染出来的页面仍然指向线上，没发布的文章和配图就是 404。
// 这个脚本在 hexo server 渲染页面时把 https://lucifer.ren/ 改写成 /，
// 图片和站内链接就都走本地的了。只在 hexo server 时生效，
// generate 和 deploy 不受影响，文章源文件不动。
//
// 用 hexo.sh 的话，cs 和 s 都会生效；首次加完要重新起一次 server 才会加载这个脚本。

'use strict';

/* global hexo */

// hexo-cli 把命令放在位置参数的第一位，加载脚本时它还没被取走
const command = (hexo.env.args._ || [])[0] || process.argv[2];

if (command === 'server' || command === 's') {
  const SITE = 'https://lucifer.ren/';

  hexo.extend.filter.register('after_render:html', data => {
    return typeof data === 'string' ? data.split(SITE).join('/') : data;
  });

  hexo.log.info('本地预览已开启：页面里的 ' + SITE + ' 按本地地址访问');
}

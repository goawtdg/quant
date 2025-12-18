const MonacoWebpackPlugin = require('monaco-editor-webpack-plugin');
const path = require('path');

module.exports = {
  webpack: {
    configure: (webpackConfig, { env, paths }) => {
      // 添加 Monaco Editor 插件
      webpackConfig.plugins.push(
        new MonacoWebpackPlugin({
          languages: ['javascript', 'typescript', 'python'],
          filename: 'static/[name].worker.js',
        })
      );

      // 修改 publicPath 以确保 worker 可以正确加载
      webpackConfig.output = {
        ...webpackConfig.output,
        globalObject: 'self',
      };

      // 禁用 source map 警告
      webpackConfig.ignoreWarnings = [/Failed to parse source map/];
      
      // 禁用 source map
      if (env === 'development') {
        webpackConfig.module.rules.forEach(rule => {
          if (rule.use && Array.isArray(rule.use)) {
            rule.use.forEach(loader => {
              if (loader.loader && loader.loader.includes('source-map-loader')) {
                loader.options = {
                  ...loader.options,
                  filterSourceMappingUrl: (url, resourcePath) => {
                    return false; // 完全禁用 source map
                  }
                };
              }
            });
          }
        });
      }

      return webpackConfig;
    },
  },
}; 
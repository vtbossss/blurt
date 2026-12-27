const path = require('path');
const { getDefaultConfig } = require('expo/metro-config');

const config = getDefaultConfig(__dirname);

// These live outside this folder, so Metro has to be told to look there
config.watchFolders = [
  ...config.watchFolders,
  path.resolve(__dirname, '../../packages/api-client'),
  path.resolve(__dirname, '../../packages/sample-recaps'),
];
// They use helpers that are installed only here
config.resolver.nodeModulesPaths = [path.resolve(__dirname, 'node_modules')];

module.exports = config;

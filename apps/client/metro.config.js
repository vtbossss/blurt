const path = require('path');
const { getDefaultConfig } = require('expo/metro-config');

const config = getDefaultConfig(__dirname);

// The API client lives outside this folder, so Metro has to be told to look there
config.watchFolders = [
  ...config.watchFolders,
  path.resolve(__dirname, '../../packages/api-client'),
];

module.exports = config;

module.exports = {
  preset: 'jest-expo',
  setupFiles: ['<rootDir>/jest.setup.js'],
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    '^@sample-recaps/(.*)$': '<rootDir>/../../packages/sample-recaps/$1',
  },
  // The API client is outside this folder, but uses helpers installed here
  modulePaths: ['<rootDir>/node_modules'],
  // The default list, plus our own API client, which is TypeScript from outside this folder
  transformIgnorePatterns: [
    '/node_modules/(?!(.pnpm|react-native|@react-native|@react-native-community|expo|@expo|@expo-google-fonts|react-navigation|@react-navigation|openapi-fetch|@blurt))',
  ],
};

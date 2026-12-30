export default {
  name: "QA Pipeline Report",
  output: './allure-report/quality',
  plugins: {
    awesome: { options: { singleFile: true, reportLanguage: 'EN', groupBy: ['epic', 'story'] } },
    dashboard: { options: { singleFile: true, reportLanguage: 'EN' } },
  },
};

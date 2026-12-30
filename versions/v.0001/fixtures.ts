import { test as base, expect } from '@playwright/test';
import * as allure from 'allure-js-commons';

/** Liga cada teste ao Jira pelo ID no título: [AIT-12-TC01]. */
export const test = base.extend<{ jiraTrace: void }>({
  jiraTrace: [async ({}, use, testInfo) => {
    const match = testInfo.title.match(/\[(([A-Z][A-Z0-9]*-\d+)-TC\d+)\]/);
    if (match) {
      const [, caseId, issueKey] = match;
      await allure.epic(issueKey.split('-')[0]);
      await allure.story(issueKey);
      await allure.label('testCase', caseId);
      await allure.link(`${process.env.JIRA_BASE_URL}/browse/${issueKey}`, issueKey, 'issue');
    }
    await use();
  }, { auto: true }],
});

export { expect };

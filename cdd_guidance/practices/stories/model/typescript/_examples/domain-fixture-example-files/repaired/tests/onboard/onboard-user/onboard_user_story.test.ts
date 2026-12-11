import { scenario, story } from "stories/story-test";
import { storedAccountCredentials } from "../examples/account-credentials.examples";

story('Onboard User', () => {
  scenario('a person signs up with stored credentials', ({ given, when, then }) => {
    given('the stored credentials of a new person', () => {
      storedAccountCredentials;
    });
    when('the person signs up', () => {});
    then('the account holds those credentials', () => {});
  });
});

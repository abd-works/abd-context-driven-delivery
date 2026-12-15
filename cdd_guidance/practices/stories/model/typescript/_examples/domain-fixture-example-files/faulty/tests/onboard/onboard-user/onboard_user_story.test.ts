import { scenario, story } from "stories/story-test";
import { storedUser } from "../examples/cognito-user";

story('Onboard User', () => {
  scenario('a person signs up with stored credentials', ({ given, when, then }) => {
    given('the stored credentials of a new person', () => {
      storedUser;
    });
    when('the person signs up', () => {});
    then('the account holds those credentials', () => {});
  });
});

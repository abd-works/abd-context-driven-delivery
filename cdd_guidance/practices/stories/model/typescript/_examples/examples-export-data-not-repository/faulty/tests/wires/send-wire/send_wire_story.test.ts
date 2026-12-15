import { scenario, story } from "stories/story-test";
import { recipientRepository } from "../examples/recipient-repository";

story('Send Wire', () => {
  scenario('a person sends a wire to a stored recipient', ({ given, when, then }) => {
    given('a stored recipient', () => {
      recipientRepository;
    });
    when('the person sends a wire to the recipient', () => {});
    then('the wire names the recipient', () => {});
  });
});

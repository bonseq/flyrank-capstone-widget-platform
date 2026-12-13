# Demo visual direction

The customer website represents Casa Sur, a fictional property agency in Córdoba.
Its primary task is to let a visitor enquire about a home. Platform setup is only
shown when the demo does not have a valid public widget ID.

## Visual language

| Token | Value | Purpose |
|---|---|---|
| White | #ffffff | Form and header surfaces. |
| Deep blue | #12334a | Brand, heading and architectural illustration. |
| Blue-grey | #e7eff4 | Page background. |
| Teal | #17676b | Main action and illustration accent. |
| Text | #263746 | Body text and form labels. |

Georgia gives the property proposition a distinct editorial voice. Arial keeps
forms and reading straightforward. Fonts and illustrations do not use remote assets.

The desktop composition places the introduction on the left and the enquiry form
on the right. On smaller screens, the form follows the introduction. The house is
drawn in CSS. The widget's Shadow DOM prevents its styles from changing the host page.

## Copy and accessibility

The current demo and v2 widget use British English. The Casa Sur brand and Córdoba
place name remain proper nouns. Loading, validation, retry, failure and success
messages are English, with live status announcements and visible keyboard focus.
The demo setup also validates public IDs with an English message.

Repeated decorative cards and metrics were removed from the initial concept. The
enquiry itself is the focal point. Dark and popover variants are configurable;
the demonstration uses the light, inline presentation.

## README presentation

The repository README follows the supplied reference's use of technology badges,
a product-flow illustration, capability tables, a Mermaid architecture diagram, setup,
test coverage and explicit limitations. Badges describe actual tools in this project.

# Privacy Policy: Autodoc

Last updated: December 22, 2026

Autodoc is a private tool used by one person, the owner of the YouTube channel **MEBODYO**, to upload
the educational videos they create to their own channel. It has no other users and no sign-up.

## Use of YouTube API Services

Autodoc uses the **YouTube API Services** to:

- upload the owner's videos to the owner's own channel, with title, description, tags, captions and thumbnail;
- read basic public statistics (view, like and comment counts) of the owner's own videos, to decide which
  topics to make next.

By using Autodoc you agree to be bound by the **YouTube Terms of Service**: https://www.youtube.com/t/terms

Google's handling of data is described in the **Google Privacy Policy**: https://policies.google.com/privacy

## What data Autodoc accesses, uses and stores

- **Accessed:** the authorized channel's own videos and their statistics. Nothing about any other user or channel.
- **Stored:** the IDs and titles of videos Autodoc uploaded, and their view/like/comment counts, in a file in this
  repository (`state/published.json`). Statistics are refreshed every run (at least daily) and never kept stale
  for more than 30 days.
- **Credentials:** the OAuth refresh token is stored only as an encrypted GitHub Actions secret, used only to upload
  and read the owner's own videos, and never shown or shared.
- **Shared:** nothing. Autodoc does not sell, share or transfer any data to third parties, and shows no ads.
- **Cookies / device data:** none. Autodoc is a script with no website, app or cookies.

## Deleting data and revoking access

- Revoke Autodoc's access at any time in the Google security settings:
  https://security.google.com/settings/security/permissions
- To delete stored data, delete the `state/published.json` file (or the whole repository). After access is revoked,
  stored API data is deleted within 7 days.

## Contact

Open an issue in this repository: https://github.com/jassaxx1/https-github.com-jassaxx1-autodoc-channel/issues

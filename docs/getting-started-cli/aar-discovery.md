# Optional AAR discovery

AAR can find anime by a description of its story or mood and recommend anime from up to five seed titles. These modes use an external service operated by the contributor.

Register for a free API key at https://aarecords.tech/signup and copy your key from https://aarecords.tech/dashboard. The free tier has daily quotas. Current limits and paid plans are at https://aarecords.tech/pricing.

Set `AAR_API_KEY` in your environment. Keep it out of shell history, shared config files and bug reports. For example, Bash can read it without echoing or saving its value in the command:

```bash
read -rsp "AAR API key: " AAR_API_KEY; echo
export AAR_API_KEY
anipy-cli --discover "a quiet journey after the heroes defeat the demon king"
anipy-cli --recommend "Steins;Gate"
anipy-cli --recommend mal:9253 al:1
unset AAR_API_KEY
```

Choose one of the returned titles, then confirm the matching title on your configured providers. Episode, language, quality, and playback selection follow the normal default-mode flow. AAR supplies catalog discovery only. It does not supply streams or download links. Availability on your configured providers is not guaranteed.

Discovery is opt-in. Existing modes make no AAR calls. Search sends the description. Recommendations send only the titles or public IDs supplied in the command and suppress other entries in the same franchise. Watch history, account credentials and lists are not uploaded. The key is sent only in the `x-api-key` header to `https://api.aarecords.tech`; requests reject redirects, time out, and are not retried automatically. See https://aarecords.tech/privacy.

The results use the safe-for-work anime catalog. `--discover` and `--recommend` are separate modes and cannot be combined with `--search` or `--seasonal-search`.

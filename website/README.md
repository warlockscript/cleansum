# CleanSum website

A static page: no scripts, nothing loaded from other sites. `styles.css` is an unchanged copy of the Sonasync site's;
`cleansum.css` holds the few additions.

**Publish on Cloudflare Pages:** make a project, leave the build command empty, set the output folder to `website`, and add the
custom domain `cleansum.alphabellsystems.com`.

**For each release:** attach the three files from `installer-output` to a GitHub release tagged `v<version>`, then change the
version in the download section of `index.html`. Change every `?v=` too, or visitors keep
seeing the old screenshots for a day. New screenshots come from the release build, in `build/shots-windows`.

# Publish the site's icons at stable addresses

A browser could draw the mark from the SVG inside the page, but a search
engine had no file to fetch for its results. Every page now links to the
same icons and web app manifest at the site's root. This replaces the part
of [0004](0004-a-page-holds-everything-it-needs.md) about the icon. The page
still carries its script, styles and type and asks no other site for a file.

## Status

The owner asked for the full set of icons on 18 December 2026, after a search
result showed a globe for the site.

## Consequences

A browser can make extra requests for the mark and reuse it across pages.
Both security policies allow images and the manifest from this site. The
deploy job admits the three new file types only at their named paths and
forbids scripts when someone opens the SVG directly. The site eval still
counts each request it sees.

## Confirmed by

`tests/test_build.py::TheBuild::test_each_page_names_its_theme_colours_and_links_to_the_sites_icons_and_manifest`,
`tests/test_icons.py::TheIcons::test_each_icon_has_the_sizes_the_pages_and_manifest_offer_even_without_share_images`,
`tests/test_workflow.py::TheWorkflow::test_the_deploy_job_uploads_only_static_files`,
and
`tests/test_workflow.py::TheWorkflow::test_the_header_policy_allows_inline_script_and_style_data_images_and_type_and_the_sites_own_address`.

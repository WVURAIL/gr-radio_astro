# Archive of the gr-rail repository

`WVURAIL/gr-rail` held the lab's GNU Radio package until December 23, 2026. Before December 22 it was called `dspira-software`.
The package is now on the `new-site` branch of `gr-radio_astro`.

This commit keeps the repository's complete history, 892 commits, with its branches and pull requests.
It also keeps 27 drafts and test versions that nothing uses; `git log` shows them.
Ordinary clones do not download it. To get all of it (about 20 MB):

```sh
git init gr-rail-archive
cd gr-rail-archive
git fetch https://github.com/WVURAIL/gr-radio_astro.git refs/archive/gr-rail/2026-12-23
git log FETCH_HEAD
```

| File | What it is |
| --- | --- |
| `pull-requests.json` | The pull requests, with their texts |
| `commit-ids.txt` | Which commit here is which original commit. The files are identical. An email address was replaced, which gives a commit and all later ones new IDs. Commits that are not listed kept theirs |

## Browse the files

| Branch or pull request | Its files |
| --- | --- |
| `main` branch | [7f975e9](https://github.com/WVURAIL/gr-radio_astro/tree/7f975e99ca4e251322594c548bbc1ceb225014a1) |
| `archive/dspira-software/2026-09-26` tag | [48b584a](https://github.com/WVURAIL/gr-radio_astro/tree/48b584a2c210b36463220d5658033ca0594a9b7b) |
| `archive/dspira-software/2026-12-22` tag | [d82560d](https://github.com/WVURAIL/gr-radio_astro/tree/d82560dc121a7c804e3fa0b0c916023d523fdb8b) |
| `archive/dspira/converter-2026-12-16` tag | [5d0e567](https://github.com/WVURAIL/gr-radio_astro/tree/5d0e567827a1fd22e84008e1573780f7dfb9a486) |
| `archive/gr-dspira/2026-12-16` tag | [39830ee](https://github.com/WVURAIL/gr-radio_astro/tree/39830ee6c5ea8582d661a621a7d89baef057b98e) |
| Pull request 1: Bump actions/setup-python from 7.0.0 to 7.1.0 in the actions-minor-and-patch group | [44a39c8](https://github.com/WVURAIL/gr-radio_astro/tree/44a39c86b51d2e8280401973aadb444cf2ab38ae) |
| Pull request 2: Plain wording in notes and comments | [8cd958c](https://github.com/WVURAIL/gr-radio_astro/tree/8cd958c65a8008944ccfd679059bb15ab1f2ab99) |
| Pull request 3: Use any LimeSDR in the spectrometer demonstration | [b862d50](https://github.com/WVURAIL/gr-radio_astro/tree/b862d504650d763f587fcc67466b65018884b49c) |
| Pull request 4: Restore the Pluto spectrometer flowgraph | [f8e6f12](https://github.com/WVURAIL/gr-radio_astro/tree/f8e6f12aa668d8847a2ea6bb69f1ded76f754072) |
| Pull request 5: Stop the window variable depending on itself | [677c911](https://github.com/WVURAIL/gr-radio_astro/tree/677c9111a48c726ccefd78f63b8d886e7e4ccf94) |
| Pull request 6: Use PyYAML 6.0.5 in the flowgraph check | [da93bdd](https://github.com/WVURAIL/gr-radio_astro/tree/da93bdd87ff8d1b3b43cec3994f8e766578cd6e1) |
| Pull request 7: Copy Glen Langston's NSF programs into DSPIRA software | [58f35b8](https://github.com/WVURAIL/gr-radio_astro/tree/58f35b84a89a86577ead39006cfb3b67ea3fc496) |
| Pull request 8: Follow the install guide on three Ubuntus, and point to the related packages | [7b44013](https://github.com/WVURAIL/gr-radio_astro/tree/7b440138d7632ab958feef08802e96d069b9a76c) |
| Pull request 9: Use GNU Radio's standard package layout | [f9eed2a](https://github.com/WVURAIL/gr-radio_astro/tree/f9eed2a8236aae30f0dc705a20f7675c3d90fef4) |

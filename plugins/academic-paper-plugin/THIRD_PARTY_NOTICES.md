# Third-party notices

The plugin controller and original workflow content use the bundled MIT License.

- The IEEEtran class and derived IEEEtran_test.bst are distributed under LPPL 1.3. The local style preserves the template author-list settings. A stray trailing X was removed on 2026-12-25.
  Retain their file headers and see <https://www.latex-project.org/lppl/lppl-1-3c/>.
- `nature-writing`, `nature-citation`, `nature-polishing`, `nature-figure`, and `nature-reviewer`
  derive from Yuan1z0825/nature-skills under Apache License 2.0; see
  <https://www.apache.org/licenses/LICENSE-2.0>.
- `scientific-writing` derives from K-Dense-AI/scientific-agent-skills under MIT License.
- Visio Scientific Illustrator is an independent optional installation and is not redistributed
  in this plugin.

Nature Skills runtime sources at https://github.com/Yuan1z0825/nature-skills/tree/f8896bc3cd762aedb1cd5297174574ea9e36da18, including nature-shared 1.6.0 under Apache-2.0.
The local figure subset excludes third-party demos and their catalog. Local changes adapt reference paths and explicit input and error handling in figure and citation tools.

The local writing and polishing entry points now use the selected LaTeX project. The scientific-writing guidance defers figure choices to the venue and author.

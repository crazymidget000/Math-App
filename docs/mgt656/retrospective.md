# Project Retrospective

## What went well

Building Math Quest over four sprints let us grow from a working skeleton into a five-stage game with player profiles, AI hints, and a public A/B experiment. Dividing responsibility across gameplay, interface, testing, deployment, and documentation gave each teammate a clear area to own. Automated tests checked arithmetic and application behavior, while Allison's manual testing on staging and production checked the experience players actually received. Using both approaches helped us catch different kinds of problems.

## What we would do differently

We would reserve more time for integration and deployed testing before the deadline. During manual testing, Allison discovered that Stage 5 was missing from the playable game. She reported it to JT, who asked the AI coding agent to revise the code; Allison then retested through the final boss victory. Separately, merging Stage 5 exposed older tests that assumed only four stages existed. Those assumptions were corrected in [PR #59](https://github.com/crazymidget000/Math-App/pull/59). Next time, each feature's acceptance check would include the complete player journey and its effects on existing tests. We would also update documentation alongside implementation so that completed features are not still described as planned.

## How our use of AI agents changed

Our experience shifted the emphasis from generating individual features to checking how they worked together. AI helped produce code, tests, and documentation, but a completion summary did not establish that the deployed game met the requirements. The Stage 5 experience made concrete feedback especially valuable: describe the missing behavior, have the agent revise the implementation, and replay the affected journey. We learned to keep responsibility for acceptance with the team, review generated changes against the original story, and distinguish automated results, manual observations, and unverified deployment claims.

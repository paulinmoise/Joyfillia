// JOYBOT: the one set-up for the tests of the git doors that are not about Low (brief 277, send-back 1). They run the
// app's git at the Owner's level, as they did before slice 1: on Windows the app's own default is Low, which with no
// launcher refuses every git (fail closed), and that is the app's rule, not what these tests are about. Imported
// first by each such test file; what the tests assert is unchanged. The Low tests (`git-level`, `git-ipc-level`,
// `git-low-windows`) set their own level and do not import this.
//
// - the doors' level: Low switched off, so gitLevel says the Owner's (no-console-git.ts; the context lives on the
//   global object, so a test that resets its modules keeps it);
// - the host run by a test itself, with the test's environment: it is told `owner` (a host told no level counts as
//   Low on Windows). A plan of the app always names its own level, whatever this says.
import { configureGitLevel } from './no-console-git'

configureGitLevel({ lowOn: () => false })
process.env.HERMES_GIT_LEVEL = 'owner'

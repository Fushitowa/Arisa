import { existsSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { join } from 'node:path'

const windows = process.platform === 'win32'
const local = join('backend', '.venv', windows ? 'Scripts' : 'bin', windows ? 'python.exe' : 'python')
const python = existsSync(local) ? local : windows ? 'python' : 'python3'
const result = spawnSync(python, ['scripts/update_arisa_context.py'], { stdio: 'inherit' })
if (result.error) console.error(result.error.message)
process.exit(result.status ?? 1)

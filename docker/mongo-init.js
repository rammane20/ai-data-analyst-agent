// Runs automatically ONCE when the MongoDB Docker volume is first created.
// Creates a dedicated application user that has ONLY the `read` role
// on the target database (defense in depth: even if the LLM bypasses code
// checks, MongoDB itself refuses writes, updates, deletes, or drops).

const appDbName = process.env.MONGO_APP_DB;
const roUser = process.env.MONGO_RO_USER;
const roPassword = process.env.MONGO_RO_PASSWORD;

if (!appDbName || !roUser || !roPassword) {
  throw new Error(
    "Missing required env vars for mongo-init.js: MONGO_APP_DB, MONGO_RO_USER, MONGO_RO_PASSWORD"
  );
}

const appDb = db.getSiblingDB(appDbName);

appDb.createUser({
  user: roUser,
  pwd: roPassword,
  roles: [{ role: "read", db: appDbName }],
});

print(`Created read-only user '${roUser}' on database '${appDbName}' (role: read only).`);

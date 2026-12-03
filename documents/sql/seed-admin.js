// Creates a default company and super admin in an empty Admin Vault database.
// Run once, after the backend has started and created the tables:
//   node documents/sql/seed-admin.js
const crypto = require('crypto');
const bcrypt = require('bcrypt');
const mysql = require('mysql2/promise');
const path = require('path');
require('dotenv').config({ path: path.resolve(__dirname, '../environments/dev.env') });

const EMAIL = process.env.SEED_EMAIL || 'admin@adminvault.com';
const PASSWORD = process.env.SEED_PASSWORD || 'Admin@1234';
const COMPANY = process.env.SEED_COMPANY || 'Admin Vault Demo';

(async () => {
    const db = await mysql.createConnection({
        host: process.env.DB_HOST, port: +(process.env.DB_PORT || 3306),
        user: process.env.DB_USERNAME, password: process.env.DB_PASSWORD, database: process.env.DB_DATABASE,
    });
    let [rows] = await db.query('SELECT id FROM company_info WHERE company_name = ? LIMIT 1', [COMPANY]);
    let companyId = rows[0]?.id;
    if (!companyId) {
        const [r] = await db.query(
            'INSERT INTO company_info (company_name, location, est_date, email) VALUES (?, ?, ?, ?)',
            [COMPANY, 'HQ', new Date().toISOString().slice(0, 10), EMAIL]);
        companyId = r.insertId;
    }
    // The browser sends SHA-256(password); the API stores bcrypt of that value.
    const sha = crypto.createHash('sha256').update(PASSWORD).digest('hex');
    const hash = await bcrypt.hash(sha, 10);
    await db.query(
        `INSERT INTO auth_users (full_name, company_id, email, password_hash, user_role, status, password_changed_at)
         VALUES (?, ?, ?, ?, 'super_admin', 1, NOW())
         ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash), user_role = 'super_admin', status = 1`,
        ['Super Admin', companyId, EMAIL, hash]);
    console.log(`Seeded.\n  Email:    ${EMAIL}\n  Password: ${PASSWORD}\n  Company:  ${COMPANY} (id ${companyId})`);
    await db.end();
})().catch(e => { console.error(e.message); process.exit(1); });

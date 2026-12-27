CREATE TABLE e3_approval (
    singleton TINYINT PRIMARY KEY CHECK (singleton = 1),
    history ENUM('primary','control') NOT NULL,
    approval_revision CHAR(32) NOT NULL,
    catalogue VARCHAR(64) NOT NULL,
    cluster_uuid CHAR(36) NOT NULL,
    registrar VARCHAR(128) NOT NULL,
    controller VARCHAR(128) NOT NULL,
    sidecar VARCHAR(128) NOT NULL,
    phase ENUM('open','draining','closed') NOT NULL DEFAULT 'closed',
    write_seq BIGINT UNSIGNED NOT NULL DEFAULT 0,
    CHECK (registrar <> controller AND registrar <> sidecar AND controller <> sidecar)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE e1_sequences (
    role VARCHAR(16) PRIMARY KEY,
    next_version BIGINT UNSIGNED NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO e1_sequences (role, next_version) VALUES ('model', 1), ('replay', 1), ('training', 1);

CREATE TABLE e1_modules (
    role VARCHAR(16) NOT NULL,
    version BIGINT UNSIGNED NOT NULL,
    identity_key BINARY(32) NOT NULL,
    source LONGTEXT NOT NULL,
    requirements TEXT NOT NULL,
    origin ENUM('builtin', 'client') NOT NULL,
    registered_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (role, version),
    UNIQUE KEY unique_submission (role, identity_key),
    FOREIGN KEY (role) REFERENCES e1_sequences(role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE e1_rejections (
    role VARCHAR(16) NOT NULL,
    identity_key BINARY(32) NOT NULL,
    source LONGTEXT NOT NULL,
    requirements TEXT NOT NULL,
    error TEXT NOT NULL,
    recorded_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (role, identity_key),
    FOREIGN KEY (role) REFERENCES e1_sequences(role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

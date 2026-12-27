CREATE TABLE e2_runs (
    history ENUM('primary','control') NOT NULL,
    approval_revision CHAR(32) NOT NULL,
    simulation_id CHAR(32) PRIMARY KEY,
    identity_key BINARY(32) NOT NULL,
    config JSON NOT NULL,
    status VARCHAR(24) NOT NULL,
    attempt INT UNSIGNED NOT NULL DEFAULT 0,
    failed_at BIGINT UNSIGNED,
    diagnostic JSON,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    ended_at DATETIME(6),
    INDEX matching (identity_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE e2_slot (
    slot_id TINYINT PRIMARY KEY CHECK (slot_id = 1),
    simulation_id CHAR(32),
    owner CHAR(32),
    halted BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (simulation_id) REFERENCES e2_runs(simulation_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO e2_slot (slot_id) VALUES (1);

CREATE TABLE e2_attempts (
    simulation_id CHAR(32) NOT NULL,
    attempt INT UNSIGNED NOT NULL,
    owner CHAR(32) NOT NULL UNIQUE,
    status VARCHAR(24) NOT NULL,
    diagnostic JSON,
    started_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    ended_at DATETIME(6),
    PRIMARY KEY (simulation_id, attempt),
    FOREIGN KEY (simulation_id) REFERENCES e2_runs(simulation_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE e2_pods (
    simulation_id CHAR(32) NOT NULL,
    attempt INT UNSIGNED NOT NULL,
    namespace VARBINARY(255) NOT NULL,
    retired BOOLEAN NOT NULL DEFAULT FALSE,
    pod_uid VARBINARY(255) NOT NULL UNIQUE,
    PRIMARY KEY (simulation_id, attempt),
    FOREIGN KEY (simulation_id, attempt) REFERENCES e2_attempts(simulation_id, attempt)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE e2_interventions (
    simulation_id CHAR(32) NOT NULL,
    attempt INT UNSIGNED NOT NULL,
    operator_id VARCHAR(128) NOT NULL,
    authorized_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (simulation_id, attempt),
    FOREIGN KEY (simulation_id, attempt) REFERENCES e2_attempts(simulation_id, attempt)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE e2_results (
    simulation_id CHAR(32) PRIMARY KEY,
    attempt INT UNSIGNED NOT NULL,
    config JSON NOT NULL,
    report JSON NOT NULL,
    FOREIGN KEY (simulation_id, attempt) REFERENCES e2_attempts(simulation_id, attempt)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

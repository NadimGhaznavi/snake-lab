CREATE TABLE simulations (
    simulation_id VARCHAR(128) PRIMARY KEY,
    master_seed BIGINT UNSIGNED NOT NULL,
    epochs INT UNSIGNED NOT NULL,
    high_score INT UNSIGNED NOT NULL,
    config JSON NOT NULL,
    summary JSON NOT NULL,
    report_sha256 CHAR(64) NOT NULL,
    replay_observed BOOLEAN NOT NULL,
    INDEX (master_seed, epochs),
    INDEX (high_score)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE episodes (
    simulation_id VARCHAR(128) NOT NULL,
    episode INT UNSIGNED NOT NULL,
    seed BIGINT UNSIGNED NOT NULL,
    score INT UNSIGNED NOT NULL,
    steps INT UNSIGNED NOT NULL,
    reward DOUBLE NOT NULL,
    outcome VARCHAR(48) NOT NULL,
    epsilon DOUBLE,
    epsilon_injections INT UNSIGNED,
    epsilon_nice_injections INT UNSIGNED,
    loss DOUBLE,
    traced BOOLEAN NOT NULL,
    PRIMARY KEY (simulation_id, episode),
    FOREIGN KEY (simulation_id) REFERENCES simulations(simulation_id),
    INDEX (score, simulation_id),
    INDEX (epsilon_injections, epsilon_nice_injections, outcome),
    INDEX (seed)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE moves (
    simulation_id VARCHAR(128) NOT NULL,
    episode INT UNSIGNED NOT NULL,
    step INT UNSIGNED NOT NULL,
    model_action TINYINT UNSIGNED,
    executed_action TINYINT UNSIGNED NOT NULL,
    action_source VARCHAR(16) NOT NULL,
    score INT UNSIGNED NOT NULL,
    reward DOUBLE NOT NULL,
    outcome VARCHAR(48) NOT NULL,
    terminal BOOLEAN NOT NULL,
    remaining_moves INT UNSIGNED NOT NULL,
    head JSON NOT NULL,
    body JSON NOT NULL,
    heading JSON NOT NULL,
    food JSON NOT NULL,
    observation JSON NOT NULL,
    model_output JSON,
    PRIMARY KEY (simulation_id, episode, step),
    FOREIGN KEY (simulation_id, episode) REFERENCES episodes(simulation_id, episode),
    INDEX (terminal, action_source)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE replay_batches (
    simulation_id VARCHAR(128) NOT NULL,
    episode INT UNSIGNED NOT NULL,
    sample INT UNSIGNED NOT NULL,
    size INT UNSIGNED NOT NULL,
    terminal INT UNSIGNED NOT NULL,
    positive_reward INT UNSIGNED NOT NULL,
    PRIMARY KEY (simulation_id, sample),
    FOREIGN KEY (simulation_id, episode) REFERENCES episodes(simulation_id, episode)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE artifacts (
    simulation_id VARCHAR(128) NOT NULL,
    part INT UNSIGNED NOT NULL,
    content MEDIUMTEXT NOT NULL,
    PRIMARY KEY (simulation_id, part),
    FOREIGN KEY (simulation_id) REFERENCES simulations(simulation_id)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

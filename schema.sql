CREATE DATABASE IF NOT EXISTS dss_db CHARACTER SET utf8mb4;
USE dss_db;

DROP TABLE IF EXISTS evaluations;
DROP TABLE IF EXISTS criteria;
DROP TABLE IF EXISTS alternatives;
DROP TABLE IF EXISTS decision_problems;

CREATE TABLE decision_problems (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT NOT NULL
);

CREATE TABLE alternatives (
    id INT AUTO_INCREMENT PRIMARY KEY,
    problem_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    CONSTRAINT fk_alternative_problem FOREIGN KEY (problem_id)
        REFERENCES decision_problems(id) ON DELETE CASCADE
);

CREATE TABLE criteria (
    id INT AUTO_INCREMENT PRIMARY KEY,
    problem_id INT NOT NULL,
    name VARCHAR(255) NOT NULL,
    criterion_type VARCHAR(20) NOT NULL,
    weight DECIMAL(10,4) NOT NULL,
    unit VARCHAR(50) NOT NULL DEFAULT 'бал',
    CONSTRAINT ck_criterion_type CHECK (criterion_type IN ('maximize', 'minimize')),
    CONSTRAINT fk_criterion_problem FOREIGN KEY (problem_id)
        REFERENCES decision_problems(id) ON DELETE CASCADE
);

CREATE TABLE evaluations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    alternative_id INT NOT NULL,
    criterion_id INT NOT NULL,
    value DECIMAL(12,4) NOT NULL,
    CONSTRAINT uq_alternative_criterion UNIQUE (alternative_id, criterion_id),
    CONSTRAINT ck_evaluation_non_negative CHECK (value >= 0),
    CONSTRAINT fk_evaluation_alternative FOREIGN KEY (alternative_id)
        REFERENCES alternatives(id) ON DELETE CASCADE,
    CONSTRAINT fk_evaluation_criterion FOREIGN KEY (criterion_id)
        REFERENCES criteria(id) ON DELETE CASCADE
);

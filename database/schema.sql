DROP TABLE IF EXISTS matches;
DROP TABLE IF EXISTS jobs;
DROP TABLE IF EXISTS resumes;
CREATE TABLE jobs(job_id TEXT PRIMARY KEY, payload TEXT NOT NULL CHECK(json_valid(payload)));
CREATE TABLE resumes(resume_id TEXT PRIMARY KEY, payload TEXT NOT NULL CHECK(json_valid(payload)));
CREATE TABLE matches(
    resume_id TEXT REFERENCES resumes NOT NULL,
    job_id TEXT REFERENCES jobs NOT NULL,
    PRIMARY KEY(resume_id, job_id)
);

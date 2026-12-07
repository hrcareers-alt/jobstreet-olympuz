/** Authorized JobStreet Recruiter surfaces for Olympuz. */
export const JOBSTREET_LOGIN_URL = "https://ph.employer.seek.com/oauth/login";
export const JOBSTREET_DASHBOARD_URL =
  "https://ph.employer.seek.com/dashboard";
export const JOBSTREET_JOBS_URL = "https://ph.employer.seek.com/jobs";

/**
 * Browser automation against JobStreet is out of scope for this agent.
 * Humans log in with JOBSTREET_EMAIL / JOBSTREET_PASSWORD from secrets,
 * download resumes from the dashboard, and drop files into inbox/pending.
 */
export const JOBSTREET_MANUAL_STEPS = [
  `Sign in at ${JOBSTREET_LOGIN_URL}`,
  `Open the recruiter dashboard at ${JOBSTREET_DASHBOARD_URL}`,
  "Open the relevant job post and download candidate resumes through authorized JobStreet UI only",
  "Place downloaded files into olympuz-resume/inbox/pending",
  "After successful sheet upload + validation, move those candidates to Shortlist in the dashboard so they are not processed again",
] as const;

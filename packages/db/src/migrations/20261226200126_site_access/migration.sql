CREATE TABLE `site_access_attempt` (
	`ip_hash` text PRIMARY KEY,
	`failed_count` integer DEFAULT 0 NOT NULL,
	`window_started_at` integer NOT NULL,
	`locked_until` integer,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
);
--> statement-breakpoint
CREATE TABLE `site_access_config` (
	`id` text PRIMARY KEY,
	`password_hash` text NOT NULL,
	`password_version` integer DEFAULT 1 NOT NULL,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	`updated_by_email` text
);
--> statement-breakpoint
CREATE TABLE `site_access_session` (
	`id` text PRIMARY KEY,
	`token_hash` text NOT NULL UNIQUE,
	`password_version` integer NOT NULL,
	`ip_hash` text,
	`user_agent` text,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	`expires_at` integer NOT NULL,
	`revoked_at` integer
);
--> statement-breakpoint
CREATE INDEX `site_access_session_expiresAt_idx` ON `site_access_session` (`expires_at`);--> statement-breakpoint
CREATE INDEX `site_access_session_passwordVersion_idx` ON `site_access_session` (`password_version`);
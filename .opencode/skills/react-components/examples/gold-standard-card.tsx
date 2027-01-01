import React from 'react';
import { Link } from '@tanstack/react-router';

/**
 * ZeeNet adapted reference component.
 *
 * Illustrative only: this example is self-contained (no mock data module) and
 * uses the approved shadcn theme tokens plus TanStack Router. The fixed
 * `shadcn-admin` source and approved ZeeNet tokens always win over anything
 * extracted from a Stitch design. Use synthetic data only.
 */
interface ActivityCardProps {
  readonly id: string;
  readonly username: string;
  readonly action: 'MERGED' | 'COMMIT';
  readonly timestamp: string;
  readonly avatarUrl: string;
  readonly repoName: string;
}

export const ActivityCard: React.FC<ActivityCardProps> = ({
  id,
  username,
  action,
  timestamp,
  avatarUrl,
  repoName,
}) => {
  const isMerged = action === 'MERGED';

  return (
    <div
      data-card-id={id}
      className="flex min-h-14 items-center justify-between gap-4 rounded-lg bg-card p-4 shadow-sm ring-1 ring-border"
    >
      <div className="flex items-center gap-4 overflow-hidden">
        <div
          className="aspect-square h-10 w-10 flex-shrink-0 rounded-full bg-cover bg-center bg-no-repeat"
          style={{ backgroundImage: `url(${avatarUrl})` }}
          aria-label={`Avatar for ${username}`}
        />

        <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm sm:text-base">
          <Link
            to="/users/$username"
            params={{ username }}
            className="truncate font-semibold text-primary hover:underline"
          >
            {username}
          </Link>

          <span
            className={`inline-block rounded-full px-2 py-0.5 text-xs font-semibold ${
              isMerged ? 'bg-secondary text-secondary-foreground' : 'bg-primary/10 text-primary'
            }`}
          >
            {action}
          </span>

          <span className="text-muted-foreground">in</span>

          <Link
            to="/repos/$repoName"
            params={{ repoName }}
            className="truncate text-primary hover:underline"
          >
            {repoName}
          </Link>
        </div>
      </div>

      <div className="shrink-0">
        <p className="text-sm font-normal leading-normal text-muted-foreground">{timestamp}</p>
      </div>
    </div>
  );
};

export default ActivityCard;

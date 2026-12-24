import type { PremierLeagueResults } from "../lib/contract";
import { utcDate } from "../lib/format";

export function ResultCoverage({ data }: { data?: PremierLeagueResults | null }) {
  if (!data) return null;
  return (
    <aside className="callout callout--info">
      <strong>Premier League · Incomplete results</strong>
      <p>
        OpenFootball England has {data.results} results this season
        {data.latest_result_utc && `, the latest on ${utcDate(data.latest_result_utc)}`}.
        {" "}{data.missing} past kickoffs still await scores. Predictions use the available history
        and may miss recent form. For automatic checks, open <a href="#/settings">Settings</a> and
        set Approved-source refresh to “Refresh while Golavo is open”. Only validated updates apply.
      </p>
    </aside>
  );
}

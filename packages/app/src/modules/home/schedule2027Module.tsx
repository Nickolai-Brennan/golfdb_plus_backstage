import React, { useMemo, useState } from 'react';
import { HomePageWidgetBlueprint } from '@backstage/plugin-home-react/alpha';
import { createFrontendModule } from '@backstage/frontend-plugin-api';
import { MarkdownContent } from '@backstage/core-components';

// Verified snapshot from official PGA TOUR announcements (2026-08-26 and 2026-12-21).
// Backend canonical record lives in Neon reference.season_schedule.
// This browser snapshot does NOT require exposing database or service credentials.
const sourceRows = [
  [
    "PGA.2027.001",
    "The American Express",
    "2027-01-18",
    "2027-01-24",
    "PGA WEST (Pete Dye Stadium Course, Nicklaus Tournament Course, La Quinta Country Club)",
    "La Quinta, California, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.002",
    "The Sentry",
    "2027-01-25",
    "2027-01-30",
    "Torrey Pines Golf Course (South Course, North Course)",
    "San Diego, California, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.003",
    "AT&T Pebble Beach Pro-Am",
    "2027-02-01",
    "2027-02-07",
    "Pebble Beach Golf Links, Spyglass Hill Golf Course",
    "Pebble Beach, California, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.004",
    "WM Phoenix Open",
    "2027-02-08",
    "2027-02-14",
    "TPC Scottsdale (Stadium Course)",
    "Scottsdale, Arizona, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.005",
    "The Genesis Invitational",
    "2027-02-15",
    "2027-02-21",
    "The Riviera Country Club",
    "Pacific Palisades, California, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.006",
    "TBD",
    "2027-02-15",
    "2027-02-21",
    "TBD",
    "TBD",
    300,
    "opposite",
    "unverified"
  ],
  [
    "PGA.2027.007",
    "Cognizant Classic in The Palm Beaches",
    "2027-02-22",
    "2027-02-28",
    "PGA National Resort (The Champion Course)",
    "Palm Beach Gardens, Florida, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.008",
    "Cadillac Championship",
    "2027-03-01",
    "2027-03-07",
    "Trump National Doral (Blue Monster)",
    "Miami, Florida, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.009",
    "THE PLAYERS Championship",
    "2027-03-08",
    "2027-03-14",
    "TPC Sawgrass (THE PLAYERS Stadium Course)",
    "Ponte Vedra Beach, Florida, USA",
    750,
    "players",
    "unverified"
  ],
  [
    "PGA.2027.010",
    "Arnold Palmer Invitational presented by Mastercard",
    "2027-03-15",
    "2027-03-21",
    "Arnold Palmer's Bay Hill Club & Lodge",
    "Orlando, Florida, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.011",
    "Texas Children's Houston Open",
    "2027-03-22",
    "2027-03-28",
    "Memorial Park Golf Course",
    "Houston, Texas, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.012",
    "Valero Texas Open",
    "2027-03-29",
    "2027-04-04",
    "TPC San Antonio (Oaks Course)",
    "San Antonio, Texas, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.013",
    "Masters Tournament",
    "2027-04-05",
    "2027-04-11",
    "Augusta National Golf Club",
    "Augusta, Georgia, USA",
    750,
    "major",
    "unverified"
  ],
  [
    "PGA.2027.014",
    "RBC Heritage",
    "2027-04-12",
    "2027-04-18",
    "Harbour Town Golf Links",
    "Hilton Head Island, South Carolina, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.015",
    "Zurich Classic of New Orleans",
    "2027-04-19",
    "2027-04-25",
    "TPC Louisiana",
    "Avondale, Louisiana, USA",
    400,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.016",
    "THE CJ CUP Byron Nelson",
    "2027-04-26",
    "2027-05-02",
    "TPC Craig Ranch",
    "McKinney, Texas, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.017",
    "Valspar Championship",
    "2027-05-03",
    "2027-05-09",
    "Innisbrook Resort (Copperhead Course)",
    "Palm Harbor, Florida, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.018",
    "Truist Championship",
    "2027-05-10",
    "2027-05-16",
    "Quail Hollow Club",
    "Charlotte, North Carolina, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.019",
    "ONEflight Myrtle Beach Classic",
    "2027-05-10",
    "2027-05-16",
    "Dunes Golf and Beach Club",
    "Myrtle Beach, South Carolina, USA",
    300,
    "opposite",
    "unverified"
  ],
  [
    "PGA.2027.020",
    "PGA Championship",
    "2027-05-17",
    "2027-05-23",
    "PGA Frisco",
    "Frisco, Texas, USA",
    750,
    "major",
    "unverified"
  ],
  [
    "PGA.2027.021",
    "Charles Schwab Challenge",
    "2027-05-24",
    "2027-05-30",
    "Colonial Country Club",
    "Fort Worth, Texas, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.022",
    "the Memorial Tournament presented by Workday",
    "2027-05-31",
    "2027-06-06",
    "Muirfield Village Golf Club",
    "Dublin, Ohio, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.023",
    "RBC Canadian Open",
    "2027-06-07",
    "2027-06-13",
    "TPC Toronto at Osprey Valley (North Course)",
    "Caledon, Ontario, Canada",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.024",
    "U.S. Open",
    "2027-06-14",
    "2027-06-20",
    "Pebble Beach Golf Links",
    "Pebble Beach, California, USA",
    750,
    "major",
    "unverified"
  ],
  [
    "PGA.2027.025",
    "Travelers Championship",
    "2027-06-21",
    "2027-06-27",
    "TPC River Highlands",
    "Cromwell, Connecticut, USA",
    700,
    "signature",
    "unverified"
  ],
  [
    "PGA.2027.026",
    "John Deere Classic",
    "2027-06-28",
    "2027-07-04",
    "TPC Deere Run",
    "Silvis, Illinois, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.027",
    "Genesis Scottish Open",
    "2027-07-05",
    "2027-07-11",
    "The Renaissance Club",
    "North Berwick, Scotland, UK",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.028",
    "ISCO Championship",
    "2027-07-05",
    "2027-07-11",
    "Hurstbourne Country Club",
    "Louisville, Kentucky, USA",
    300,
    "opposite",
    "unverified"
  ],
  [
    "PGA.2027.029",
    "The Open Championship",
    "2027-07-12",
    "2027-07-18",
    "St Andrews Links (Old Course)",
    "Fife, Scotland, UK",
    750,
    "major",
    "unverified"
  ],
  [
    "PGA.2027.030",
    "Corales Puntacana Championship",
    "2027-07-12",
    "2027-07-18",
    "Puntacana Resort & Club (Corales Golf Course)",
    "Punta Cana, Dominican Republic",
    300,
    "opposite",
    "unverified"
  ],
  [
    "PGA.2027.031",
    "3M Open",
    "2027-07-19",
    "2027-07-25",
    "TPC Twin Cities",
    "Blaine, Minnesota, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.032",
    "Sompo Championship",
    "2027-07-26",
    "2027-08-01",
    "Silverado Resort (North Course)",
    "Napa, California, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.033",
    "GO by Raymond James",
    "2027-08-02",
    "2027-08-08",
    "Sedgefield Country Club",
    "Greensboro, North Carolina, USA",
    500,
    "regular",
    "unverified"
  ],
  [
    "PGA.2027.034",
    "FedEx St. Jude Championship",
    "2027-08-09",
    "2027-08-15",
    "TPC Southwind",
    "Memphis, Tennessee, USA",
    750,
    "playoff",
    "unverified"
  ],
  [
    "PGA.2027.035",
    "BMW Championship",
    "2027-08-16",
    "2027-08-22",
    "Liberty National Golf Club",
    "Jersey City, New Jersey, USA",
    750,
    "playoff",
    "unverified"
  ],
  [
    "PGA.2027.036",
    "TOUR Championship",
    "2027-08-23",
    "2027-08-29",
    "East Lake Golf Club",
    "Atlanta, Georgia, USA",
    null,
    "playoff",
    "unverified"
  ],
  [
    "PGA.2027.037",
    "Biltmore Championship Asheville",
    "2027-09-27",
    "2027-10-03",
    "The Cliffs at Walnut Cove",
    "Asheville, North Carolina, USA",
    500,
    "fall",
    "unverified"
  ],
  [
    "PGA.2027.038",
    "Bank of Utah Championship",
    "2027-10-04",
    "2027-10-10",
    "Black Desert Resort Golf Course",
    "Ivins, Utah, USA",
    500,
    "fall",
    "unverified"
  ],
  [
    "PGA.2027.039",
    "Baycurrent Classic",
    "2027-10-18",
    "2027-10-24",
    "Yokohama Country Club",
    "Yokohama, Japan",
    500,
    "fall",
    "unverified"
  ],
  [
    "PGA.2027.040",
    "World Wide Technology Championship",
    "2027-11-01",
    "2027-11-07",
    "El Cardonal at Diamante",
    "Los Cabos, Mexico",
    500,
    "fall",
    "unverified"
  ],
  [
    "PGA.2027.041",
    "Butterfield Bermuda Championship",
    "2027-11-08",
    "2027-11-14",
    "Port Royal Golf Course",
    "Southampton, Bermuda",
    500,
    "fall",
    "unverified"
  ],
  [
    "PGA.2027.042",
    "The RSM Classic",
    "2027-11-15",
    "2027-11-21",
    "Sea Island Golf Club",
    "St. Simons Island, Georgia, USA",
    500,
    "fall",
    "unverified"
  ]
] as Array<[string,string,string,string,string,string,number|null,string,string]>;

type ScheduleRow = {
  scheduleId:string; name:string; start:string; end:string; course:string; location:string;
  points:number|null; category:string; identityStatus:string;
};
const rows:ScheduleRow[] = sourceRows.map(([scheduleId,name,start,end,course,location,points,category,identityStatus])=>({
  scheduleId,name,start,end,course,location,points,category,identityStatus,
}));

const scheduleStyle: React.CSSProperties = { width:'100%',borderCollapse:'collapse',fontSize:'0.88rem' };
const cellStyle: React.CSSProperties = { borderBottom:'1px solid #d9dde2',padding:'9px 12px',textAlign:'left',verticalAlign:'top' };

function SeasonSchedule2027() {
  const [search,setSearch]=useState('');
  const [category,setCategory]=useState('all');
  const filtered=useMemo(()=>rows.filter(row=>
    (category==='all'||row.category===category) &&
    [row.name,row.course,row.location].some(value=>value.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase()))
  ),[search,category]);
  return (
    <section aria-label="2027 PGA TOUR schedule">
      <p>42 official tournament weeks, including six FedExCup Fall events. Source snapshot checked 22 December 2026. Dates are event-week windows, not independently confirmed competition dates.</p>
      <div style={{display:'flex',flexWrap:'wrap',gap:12,marginBottom:14}}>
        <label>
          Search tournaments
          <input aria-label="Search tournaments" type="search" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Event, course, location" style={{display:'block',padding:8,minWidth:230}} />
        </label>
        <label>
          Category
          <select aria-label="Filter category" value={category} onChange={e=>setCategory(e.target.value)} style={{display:'block',padding:8}}>
            <option value="all">All events</option>
            <option value="regular">Regular</option>
            <option value="signature">Signature</option>
            <option value="major">Major</option>
            <option value="players">THE PLAYERS</option>
            <option value="opposite">Opposite field</option>
            <option value="playoff">Playoffs</option>
            <option value="fall">FedExCup Fall</option>
          </select>
        </label>
      </div>
      <p aria-live="polite">{filtered.length} of {rows.length} events shown</p>
      <div style={{overflowX:'auto',maxHeight:480,overflowY:'auto'}}>
        <table style={scheduleStyle}>
          <thead><tr><th style={cellStyle}>Event week</th><th style={cellStyle}>Tournament</th><th style={cellStyle}>Course / Location</th><th style={cellStyle}>Type</th><th style={cellStyle}>FedExCup pts</th></tr></thead>
          <tbody>{filtered.map(row=><tr key={row.scheduleId}>
            <td style={cellStyle}>{row.start} — {row.end}</td>
            <td style={cellStyle}><strong>{row.name}</strong><div style={{fontSize:'0.78rem',opacity:0.7}}>{row.scheduleId}</div></td>
            <td style={cellStyle}>{row.course}<div>{row.location}</div></td>
            <td style={cellStyle}>{row.category}</td>
            <td style={cellStyle}>{row.points??'Not specified'}</td>
          </tr>)}</tbody>
        </table>
      </div>
      <p style={{fontSize:'0.8rem',marginTop:12}}>
        Official PGA TOUR IDs are pending verification. One tournament is still marked TBD.
        Source: <a href="https://www.pgatour.com/article/news/latest/2026/08/26/pga-tour-announces-2027-schedule-through-tour-championship" target="_blank" rel="noopener noreferrer">2027 season release</a>
        {' · '}
        <a href="https://www.pgatour.com/article/news/latest/2026/12/21/2027-fedexcup-fall-schedule-revealed" target="_blank" rel="noopener noreferrer">2027 fall release</a>.
      </p>
    </section>
  );
}

const scheduleWidget = HomePageWidgetBlueprint.make({
  name:'pga-2027-schedule',
  params:{
    name:'Pga2027Schedule',
    title:'2027 PGA TOUR Tournament Schedule',
    description:'Official sourced 2027 PGA TOUR event-week calendar',
    components:async()=>({Content:SeasonSchedule2027}),
  },
});

export const schedule2027Module=createFrontendModule({
  pluginId:'home',
  extensions:[scheduleWidget],
});

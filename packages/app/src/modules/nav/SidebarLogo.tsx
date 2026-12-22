import {
  Link,
  sidebarConfig,
  useSidebarOpenState,
} from '@backstage/core-components';
import { makeStyles } from '@material-ui/core';

const useStyles = makeStyles({
  root: {
    height: 3 * sidebarConfig.logoHeight,
    display: 'flex',
    alignItems: 'center',
    padding: '0 16px',
  },
  link: { color: 'inherit', fontWeight: 700, whiteSpace: 'nowrap', fontSize: 18 },
});

// Use the project name, not the stock Backstage SVG marks.
export const SidebarLogo = () => {
  const classes = useStyles();
  const { isOpen } = useSidebarOpenState();
  return (
    <div className={classes.root}>
      <Link to="/" underline="none" className={classes.link} aria-label="GolfDB+ catalog">
        {isOpen ? 'GolfDB+' : 'G+'}
      </Link>
    </div>
  );
};

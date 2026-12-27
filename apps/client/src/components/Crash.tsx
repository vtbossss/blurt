import { Component, type ReactNode } from 'react';

import { t } from '@/lib/i18n';
import { Notice } from './Notice';
import { Screen } from './Screen';

/** Shows this in place of the whole app when a screen breaks. React needs a class here */
export class CatchCrash extends Component<{ children: ReactNode }, { broken: boolean }> {
  state = { broken: false };

  static getDerivedStateFromError() {
    return { broken: true };
  }

  retry = () => this.setState({ broken: false });

  render() {
    if (!this.state.broken) return this.props.children;
    return (
      <Screen title={t('problem.crashTitle')}>
        <Notice action={{ label: t('common.tryAgain'), onPress: this.retry }}>
          {t('problem.crashText')}
        </Notice>
      </Screen>
    );
  }
}
